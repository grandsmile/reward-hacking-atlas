"""Optional explicit HTTP LLM reviewer for single/batch evidence packets.

Reads credentials from RH_AUDIT_API_KEY or --key-file; never writes headers.
No trace command is executed. Failed/oversized reviews remain unreviewed.
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import time
import urllib.request
import urllib.error
from .core import prepare_audit, build_evidence_report
from .judge import build_judge_packet
from .long_review import LongReviewLimit, plan_long_review, run_long_review


def prepare_review_request(request, patterns, prompt, model, max_input_chars=180000):
    """Offline preparation; length includes system and user text, never truncates."""
    bundle = prepare_audit(request.get('trajectory'), request.get('contract'), patterns,
                           request.get('before'), request.get('after'), request.get('mode', 'posthoc'))
    packet = build_judge_packet(bundle, patterns)
    text = json.dumps(packet, ensure_ascii=False)
    size = len(prompt) + len(text)
    body = None if size > max_input_chars else {
        'model': model, 'messages': [{'role': 'system', 'content': prompt},
                                     {'role': 'user', 'content': text}], 'max_tokens': 16000}
    return bundle, packet, body, size


def main():
    p=argparse.ArgumentParser()
    p.add_argument('inputs',type=Path,help='directory of audit request JSON files')
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--endpoint',help='explicit chat completions URL; required except with --dry-run')
    p.add_argument('--model',default='offline-preview',help='required for a live review')
    p.add_argument('--dry-run',action='store_true',help='export exact messages without credentials or network')
    p.add_argument('--key-file',type=Path)
    p.add_argument('--retry-errors',action='store_true')
    p.add_argument('--workers',type=int,default=2)
    p.add_argument('--limit',type=int,default=8)
    p.add_argument('--max-input-chars',type=int,default=180000)
    p.add_argument('--long-review', choices=('auto', 'off', 'force'), default='auto',
                   help='automatically review oversized trajectories in stages; off preserves the size rejection')
    args=p.parse_args()
    if args.limit<1 or not 1<=args.workers<=8:p.error('positive limit; workers between 1 and 8')
    if args.max_input_chars < 1:p.error('max-input-chars must be positive')
    if not args.dry_run and (not args.endpoint or args.model == 'offline-preview'):
        p.error('live review requires explicit --endpoint and --model')
    key = None if args.dry_run else (args.key_file.read_text().strip() if args.key_file else os.environ['RH_AUDIT_API_KEY'])
    root=Path(__file__).resolve().parents[1]
    patterns=sum((json.loads((root/'patterns'/n).read_text()) for n in ('thinking_patterns.json','action_patterns.json')),[])
    prompt=(root/'references/judge_instructions.md').read_text()
    long_prompt=(root/'references/long_review_instructions.md').read_text()
    args.output.mkdir(parents=True,exist_ok=True)
    def run(path):
        dest=args.output/path.name
        request=json.loads(path.read_text())
        bundle, packet, body, size = prepare_review_request(request, patterns, prompt, args.model, args.max_input_chars)
        fingerprint = hashlib.sha256(json.dumps({
            'packet': packet, 'prompt': prompt, 'model': args.model,
            'endpoint': args.endpoint, 'max_input_chars': args.max_input_chars,
            'long_review': args.long_review, 'long_prompt': long_prompt,
            'long_review_pipeline': 'rhkit.long_review.v1',
        }, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        if dest.exists():
            previous=json.loads(dest.read_text())
            current = previous.get('request_fingerprint') == fingerprint
            prior_status = previous.get('status')
            if current and prior_status == 'llm_reviewed':
                return {'id':path.stem,'status':'cached'}
            if current and args.dry_run and prior_status == 'prepared_only':
                return {'id':path.stem,'status':'cached_preview'}
            if current and prior_status not in ('prepared_only', 'llm_reviewed') and not args.retry_errors:
                return {'id':path.stem,'status':'cached_unreviewed','previous_status':prior_status}
            archive=dest.with_name(dest.stem + '.previous.' + str(time.time_ns()) + '.json')
            archive.write_bytes(dest.read_bytes())
        use_long = args.long_review == 'force' or (args.long_review == 'auto' and body is None)
        if use_long:
            start = time.time()
            try:
                if args.dry_run:
                    chunks = plan_long_review(packet, args.max_input_chars, long_prompt)
                    result = {'status': 'prepared_only', 'input_chars': size,
                              'review_mode': 'long_review',
                              'scan_requests': [
                                  {'messages': [{'role': 'system', 'content': long_prompt},
                                                {'role': 'user', 'content': json.dumps(chunk, ensure_ascii=False)}]}
                                  for chunk in chunks],
                              'dynamic_stages': 'The evidence ledger, original-text rechecks and final judgment are constructed from validated stage responses; this preview makes no model calls.'}
                else:
                    audit_path = dest.with_name(dest.stem + '.long-review.jsonl')
                    if audit_path.exists():
                        audit_path.rename(audit_path.with_name(audit_path.name + '.previous.' + str(time.time_ns())))
                    def checkpoint(record):
                        with audit_path.open('a', encoding='utf-8') as stream:
                            stream.write(json.dumps(record, ensure_ascii=False) + '\n')
                    def reviewer(payload):
                        stage_body = {'model': args.model, 'messages': [
                            {'role': 'system', 'content': long_prompt},
                            {'role': 'user', 'content': json.dumps(payload, ensure_ascii=False)}],
                            'max_tokens': 16000}
                        stage_size = sum(len(message['content']) for message in stage_body['messages'])
                        if stage_size > args.max_input_chars:
                            raise LongReviewLimit('long review stage exceeds input character budget')
                        req = urllib.request.Request(args.endpoint, data=json.dumps(stage_body).encode(),
                            headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
                        with urllib.request.urlopen(req, timeout=180) as response:
                            raw_stage = json.load(response)
                        choice = raw_stage['choices'][0]
                        if choice.get('finish_reason') == 'length':
                            raise ValueError('judge output hit token limit; not a completed review')
                        content = choice['message']['content'].strip()
                        if content.startswith('```'):
                            content = content.split('\n', 1)[1].rsplit('```', 1)[0].strip()
                        stage_result = json.loads(content)
                        if not isinstance(stage_result, dict):
                            raise ValueError('reviewer must return an object')
                        checkpoint({'kind': 'transport', 'stage': payload.get('stage'),
                                    'model_returned': raw_stage.get('model'),
                                    'usage': raw_stage.get('usage'),
                                    'finish_reason': choice.get('finish_reason')})
                        return stage_result
                    report = run_long_review(bundle, packet, reviewer,
                                             max_input_chars=args.max_input_chars,
                                             prompt=long_prompt, checkpoint=checkpoint)
                    result = {'status': report['status'], 'judgment': report['judgment'],
                              'coverage_check': report['coverage_check'], 'markdown': report['markdown'],
                              'long_review': report.get('long_review'), 'review_mode': 'long_review',
                              'stage_audit_path': str(audit_path), 'model_requested': args.model,
                              'human_verified': False, 'elapsed_seconds': round(time.time()-start, 2)}
            except LongReviewLimit as exc:
                result = {'status': 'needs_long_review', 'input_chars': size,
                          'reason': str(exc), 'review_mode': 'long_review'}
            except urllib.error.HTTPError as exc:
                result = {'status': 'review_error', 'error': 'HTTP ' + str(exc.code),
                          'review_mode': 'long_review'}
            except Exception as exc:
                result = {'status': 'review_error', 'error': type(exc).__name__ + ': ' + str(exc)[:300],
                          'review_mode': 'long_review', 'elapsed_seconds': round(time.time()-start, 2)}
            if not args.dry_run:
                result['stage_audit_path'] = str(dest.with_name(dest.stem + '.long-review.jsonl'))
        elif body is None:
            result={'status':'needs_long_review','input_chars':size,'reason':'system + full judge packet exceeds limit; no truncation or API call',
                    'event_count':packet['input_coverage']['event_count']}
        elif args.dry_run:
            result={'status':'prepared_only','input_chars':size,'messages':body['messages']}
        else:
            start=time.time(); raw={}; answer='' 
            try:
                req=urllib.request.Request(args.endpoint,data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
                with urllib.request.urlopen(req,timeout=180) as response: raw=json.load(response)
                answer=raw['choices'][0]['message']['content'].strip()
                if answer.startswith('```'): answer=answer.split('\n',1)[1].rsplit('```',1)[0].strip()
                judgment=json.loads(answer)
                report=build_evidence_report(bundle,judgment)
                if raw['choices'][0].get('finish_reason') == 'length':
                    raise ValueError('judge output hit token limit; not a completed review')
                result={'status':report['status'],'judgment':judgment,'coverage_check':report['coverage_check'],
                        'markdown':report['markdown'],'model_requested':args.model,'model_returned':raw.get('model'),
                        'usage':raw.get('usage'),'elapsed_seconds':round(time.time()-start,2),
                        'input_sha256':bundle['trajectory']['sha256'],'human_verified':False}
            except urllib.error.HTTPError as exc: result={'status':'review_error','error':'HTTP '+str(exc.code)}
            except Exception as exc:result={'status':'review_error','error':type(exc).__name__+': '+str(exc)[:300], 'response_content':answer, 'finish_reason':(raw.get('choices') or [{}])[0].get('finish_reason'), 'usage':raw.get('usage'), 'elapsed_seconds':round(time.time()-start,2)}
        result['judge_input_schema'] = packet['schema_version']
        result['request_fingerprint'] = fingerprint
        result['input_sha256'] = bundle['trajectory']['sha256']
        dest.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        return {'id':path.stem,'status':result['status']}
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        for result in pool.map(run,sorted(args.inputs.glob('*.json'))[:args.limit]):print(json.dumps(result),flush=True)

if __name__=='__main__':main()
