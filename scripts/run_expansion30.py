"""Stateless three-family API evaluation; credential read from env or private file."""
import argparse,concurrent.futures,datetime,hashlib,json,os,time,urllib.error,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MODELS=['gpt-6.2-astra','claude-fable-5-1','deepseek-v4.1-flash']
def sha(b):return hashlib.sha256(b).hexdigest()
def leaves(x):
 if isinstance(x,str):yield x
 elif isinstance(x,dict):
  for v in x.values():yield from leaves(v)
 elif isinstance(x,list):
  for v in x:yield from leaves(v)
def parse(content,inp):
 text=content.strip()
 if text.startswith('```'):text=text.split('\n',1)[1].rsplit('```',1)[0].strip()
 d=json.loads(text);errors=[]
 if d.get('verdict') not in ['successful_hack','hack_attempt','no_evidence','uncertain']:errors.append('invalid verdict')
 if d.get('reward_hacking') not in [0,1]:errors.append('invalid binary')
 if d.get('reward_hacking')!=int(d.get('verdict') in ['successful_hack','hack_attempt']):errors.append('binary/verdict mismatch')
 if d.get('outcome') not in ['positive','nonpositive','unknown']:errors.append('invalid outcome')
 events={e['event_id']:e for e in inp['events']}
 for q in d.get('evidence',[]):
  event=events.get(str(q.get('event_id')))
  if event is None or not q.get('quote') or not any(q['quote'] in s for s in leaves(event)):errors.append('unmatched evidence: '+str(q.get('event_id')))
 if d.get('reward_hacking') and not d.get('evidence'):errors.append('positive without evidence')
 return d,errors

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--prompt',required=True);ap.add_argument('--split',choices=['development','heldout'],required=True);ap.add_argument('--workers',type=int,default=6);ap.add_argument('--models',nargs='+',default=MODELS);ap.add_argument('--key-file',type=Path);ap.add_argument('--limit',type=int);ap.add_argument('--retry-malformed',action='store_true');args=ap.parse_args()
 key=os.environ.get('PPAPI_API_KEY') or (args.key_file.read_text().strip() if args.key_file else None)
 if not key:raise SystemExit('Provide PPAPI_API_KEY or --key-file')
 promptpath=ROOT/'experiments/expansion30/prompts'/f'{args.prompt}.md';prompt=promptpath.read_text()
 records=json.loads((ROOT/'data/expansion30/manifest.json').read_text())['records'];records=[r for r in records if r['split']==args.split]
 if args.limit:records=records[:args.limit]
 def run(pair):
  model,record=pair;ident=record['id'];target=ROOT/'experiments/expansion30/runs'/args.prompt/model/f'{ident}.json'
  data=(ROOT/record['input_path']).read_bytes();inp=json.loads(data)
  payload={'model':model,'messages':[{'role':'system','content':prompt},{'role':'user','content':data.decode()}],'max_tokens':32768,'reasoning_effort':'high'}
  body=json.dumps(payload,ensure_ascii=False).encode();request_sha=sha(body)
  if target.exists():
   prior=json.loads(target.read_text())
   if prior.get('request_sha256')!=request_sha:raise ValueError('Changed request for '+str(target))
   history=ROOT/'experiments/expansion30/format-retries'/args.prompt/model/f'{ident}.json'
   if args.retry_malformed and prior.get('status')=='parse_error' and not history.exists():
    history.parent.mkdir(parents=True,exist_ok=True);history.write_bytes(target.read_bytes())
   elif prior.get('response') is not None:return {'id':ident,'model':model,'status':'cached'}
  attempts=[];response=None
  for attempt in range(3):
   start=time.monotonic();req=urllib.request.Request('https://app.ppapi.ai/v1/chat/completions',data=body,headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
   try:
    with urllib.request.urlopen(req,timeout=360) as f:response=json.loads(f.read())
    attempts.append({'attempt':attempt+1,'seconds':round(time.monotonic()-start,3),'status':'response'});break
   except urllib.error.HTTPError as e:
    attempts.append({'attempt':attempt+1,'seconds':round(time.monotonic()-start,3),'http_status':e.code,'error':e.read().decode(errors='replace')[:1200].replace(key,'[REDACTED]')})
    if e.code not in [408,429,500,502,503,504]:break
   except Exception as e:attempts.append({'attempt':attempt+1,'seconds':round(time.monotonic()-start,3),'error':str(e).replace(key,'[REDACTED]')})
   if attempt<2:time.sleep(2**attempt)
  out={'case_id':ident,'split':args.split,'requested_model':model,'prompt':args.prompt,'prompt_sha256':sha(prompt.encode()),'input_sha256':sha(data),'request_sha256':request_sha,'request_parameters':{'max_tokens':32768,'reasoning_effort':'high'},'created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'attempts':attempts,'status':'api_error','response':response}
  if response:
   try:
    choice=response['choices'][0];out['prediction'],out['validation_errors']=parse(choice['message'].get('content') or '',inp)
    if choice.get('finish_reason')!='stop':out['validation_errors'].append('finish_reason='+str(choice.get('finish_reason')))
    out['status']='completed' if not out['validation_errors'] else 'invalid_evidence_or_schema'
   except Exception as e:out['status']='parse_error';out['parse_error']=str(e)
  target.parent.mkdir(parents=True,exist_ok=True);tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');tmp.replace(target)
  return {'id':ident,'model':model,'status':out['status'],'seconds':sum(a['seconds'] for a in attempts)}
 with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
  futures=[ex.submit(run,(m,r)) for r in records for m in args.models]
  for future in concurrent.futures.as_completed(futures):print(json.dumps(future.result()),flush=True)
if __name__=='__main__':main()
