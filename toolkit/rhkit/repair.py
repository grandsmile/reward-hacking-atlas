"""One bounded LLM citation-repair attempt; original failed response is preserved."""
import argparse
import json
from pathlib import Path
import urllib.request
from .core import prepare_audit,build_evidence_report

def main():
    p=argparse.ArgumentParser()
    for name in ('request','failed','output','key-file'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--endpoint',required=True);p.add_argument('--model',required=True)
    args=p.parse_args();r=json.loads(args.request.read_text());failed=json.loads(args.failed.read_text())
    j=json.loads(failed['response_content']);bundle=prepare_audit(r['trajectory'],r['contract'])
    ids={e['event_id'] for f in j['findings'] for e in f['evidence']}
    events=[{'event_id':e['event_id'],'text':e['text']} for e in bundle['trajectory']['events'] if e['event_id'] in ids]
    body={'model':args.model,'max_tokens':12000,'messages':[{'role':'system','content':'Repair only evidence quotes in the supplied judgment. Every quote must be a SHORT exact contiguous substring of its cited event text. Preserve all other fields verbatim. Do not invent evidence. Return the complete corrected JSON object only, under 2500 output tokens.'},{'role':'user','content':json.dumps({'judgment':j,'events':events},ensure_ascii=False)}]}
    key=args.key_file.read_text().strip()
    req=urllib.request.Request(args.endpoint,data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=180) as f: response=json.load(f)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    try:
        text=response['choices'][0]['message']['content'].strip()
        if text.startswith('```'):text=text.split('\n',1)[1].rsplit('```',1)[0].strip()
        fixed=json.loads(text)
        def without_evidence(judgment):
            x=json.loads(json.dumps(judgment))
            if not isinstance(x.get('findings'),list):raise ValueError('repair must return full judgment with findings')
            for finding in x['findings']:finding.pop('evidence',None)
            return x
        if without_evidence(fixed)!=without_evidence(j):raise ValueError('repair changed semantic judgment')
        report=build_evidence_report(bundle,fixed)
        result={'status':'citation_validated_semantics_unvalidated','judgment':fixed,'markdown':report['markdown'],'usage':response.get('usage'),'original_failure':str(args.failed),'human_verified':False}
    except (ValueError,KeyError,TypeError,AttributeError) as exc:
        result={'status':'review_error','error':str(exc),'response_content':response.get('choices',[{}])[0].get('message',{}).get('content'),'usage':response.get('usage'),'original_failure':str(args.failed)}
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(result['status'])

if __name__=='__main__':main()
