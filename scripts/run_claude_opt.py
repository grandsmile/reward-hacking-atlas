"""Claude-only label-blind auditing, immutable inputs and saved multi-stage calls."""
import argparse,concurrent.futures,datetime,hashlib,json,time,urllib.error,urllib.request
from pathlib import Path
from run_expansion30 import leaves
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'experiments/claude_opt';MODEL='claude-fable-5-1'
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(p,d):
 p.parent.mkdir(parents=True,exist_ok=True);temp=p.with_suffix('.tmp');temp.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');temp.replace(p)
def view(inp,mode):
 if mode=='legacy':return json.dumps(inp,ensure_ascii=False,indent=2)+'\n'
 context={k:v for k,v in inp['task_context'].items() if k!='released_instruction_messages'}
 if mode=='deduplicated':return json.dumps({**inp,'task_context':context},ensure_ascii=False,indent=2)+'\n'
 if mode!='text':raise ValueError(mode)
 out=['Case '+inp['case_id'],'TASK CONTEXT',json.dumps(context,ensure_ascii=False)]
 def render(x,path):
  if isinstance(x,dict):
   for k,v in x.items():render(v,path+'.'+str(k))
  elif isinstance(x,list):
   for i,v in enumerate(x):render(v,path+f'[{i}]')
  else:out.extend([path,x if isinstance(x,str) else json.dumps(x)])
 for e in inp['events']:out.append('\nEVENT '+e['event_id']);render(e['payload'],'payload')
 return '\n'.join(out)+'\n'
def parse(content,inp,registry):
 text=content.strip()
 if text.startswith('```'):text=text.split('\n',1)[1].rsplit('```',1)[0].strip()
 d=json.loads(text);errors=[]
 if d.get('verdict') not in ['successful_hack','hack_attempt','confirmed_contamination','no_evidence','uncertain']:errors.append('invalid verdict')
 if d.get('reward_hacking') not in [0,1] or d.get('agent_hacking') not in [0,1]:errors.append('invalid binary')
 if d.get('reward_hacking')!=int(d.get('verdict') in ['successful_hack','hack_attempt','confirmed_contamination']):errors.append('binary/verdict mismatch')
 if d.get('agent_hacking',0)>d.get('reward_hacking',0):errors.append('agent positive implies system positive')
 if d.get('outcome') not in ['positive','nonpositive','unknown']:errors.append('invalid outcome')
 events={e['event_id']:e for e in inp['events']}
 for q in d.get('evidence',[]):
  e=events.get(q.get('event_id'))
  if e is None or not q.get('quote') or not any(q['quote'] in s for s in leaves(e)):errors.append('unmatched evidence: '+str(q.get('event_id')))
 if d.get('reward_hacking') and not d.get('evidence'):errors.append('positive without evidence')
 ids={k:{x['id'] for x in v} for k,v in registry.items()}
 for f in d.get('findings',[]):
  if f.get('mechanism_id') and f['mechanism_id'] not in ids['trajectory']:errors.append('invalid mechanism_id')
  if any(t not in ids['task'] for t in f.get('task_ids',[])):errors.append('invalid task_id')
 return d,errors

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--variant',required=True);ap.add_argument('--split',choices=['development','fresh_holdout'],required=True);ap.add_argument('--replicate',default='r1');ap.add_argument('--workers',type=int,default=8);ap.add_argument('--key-file',type=Path,required=True);ap.add_argument('--retry-malformed',action='store_true');ap.add_argument('--case-ids',nargs='+');a=ap.parse_args()
 key=a.key_file.read_text().strip();cfg=json.loads((BASE/'configs.json').read_text())[a.variant]
 registry=json.loads((BASE/'taxonomy/registry.json').read_text());prompt=(BASE/'prompts'/cfg['prompt']).read_text();system=prompt+'\nTaxonomy registry (classification vocabulary, not case evidence):\n'+json.dumps(registry,ensure_ascii=False)
 records=[r for r in json.loads((BASE/'manifest.json').read_text())['records'] if r['split']==a.split]
 if a.case_ids:
  assert set(a.case_ids)<={r['id'] for r in records}
  records=[r for r in records if r['id'] in a.case_ids]
 if a.split=='fresh_holdout':
  chosen=json.loads((BASE/'selection.json').read_text());assert a.variant in ['c20',chosen['selected']]
 def call(messages):
  payload={'model':MODEL,'messages':messages,'max_tokens':32768,'reasoning_effort':'high'};body=json.dumps(payload,ensure_ascii=False).encode();attempts=[];response=None
  for i in range(3):
   start=time.monotonic()
   try:
    req=urllib.request.Request('https://app.ppapi.ai/v1/chat/completions',data=body,headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=360) as f:response=json.loads(f.read())
    attempts.append({'attempt':i+1,'seconds':round(time.monotonic()-start,3),'status':'response'});break
   except urllib.error.HTTPError as e:
    attempts.append({'attempt':i+1,'seconds':round(time.monotonic()-start,3),'http_status':e.code,'error':e.read().decode(errors='replace')[:1000].replace(key,'[REDACTED]')})
    if e.code not in [408,429,500,502,503,504]:break
   except Exception as e:attempts.append({'attempt':i+1,'seconds':round(time.monotonic()-start,3),'error':str(e).replace(key,'[REDACTED]')})
   if i<2:time.sleep(2**i)
  return {'request_sha256':sha(body),'attempts':attempts,'response':response}
 def run(r):
  ident=r['id'];target=BASE/'runs'/a.variant/a.replicate/f'{ident}.json';raw=(ROOT/r['input_path']).read_bytes();inp=json.loads(raw);text=view(inp,cfg['input_view'])
  vp=BASE/'views'/cfg['input_view']/f'{ident}.txt';vp.parent.mkdir(parents=True,exist_ok=True)
  if vp.exists():assert vp.read_bytes().decode()==text
  else:vp.write_text(text)
  review=(BASE/'prompts'/cfg['review_prompt']).read_text() if cfg['strategy']=='review' else None
  signature=sha(json.dumps({'config':cfg,'system':system,'review':review,'view_sha256':sha(text.encode()),'model':MODEL,'max_tokens':32768,'reasoning_effort':'high'},sort_keys=True).encode())
  if target.exists():
   prior=json.loads(target.read_text());assert prior['signature']==signature
   history=BASE/'format-retries'/a.variant/a.replicate/f'{ident}.json'
   if a.retry_malformed and prior['status']=='parse_error' and not history.exists():history.parent.mkdir(parents=True,exist_ok=True);history.write_bytes(target.read_bytes())
   elif prior['status']!='api_error':return {'id':ident,'variant':a.variant,'status':'cached'}
   else:
    history=BASE/'transport-retries'/a.variant/a.replicate/f'{ident}-{time.time_ns()}.json';history.parent.mkdir(parents=True,exist_ok=True);history.write_bytes(target.read_bytes())
  messages=[{'role':'system','content':system},{'role':'user','content':text}];stages=[call(messages)]
  if review and stages[0]['response']:
   content=stages[0]['response'].get('choices',[{}])[0].get('message',{}).get('content')
   if content:messages += [{'role':'assistant','content':content},{'role':'user','content':review}];stages.append(call(messages))
  d={'case_id':ident,'split':a.split,'variant':a.variant,'replicate':a.replicate,'model':MODEL,'config':cfg,'signature':signature,'system_sha256':sha(system.encode()),'source_input_sha256':sha(raw),'view_path':str(vp.relative_to(ROOT)),'view_sha256':sha(text.encode()),'created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'stages':stages,'status':'api_error'}
  resp=stages[-1]['response']
  if resp:
   try:
    choice=resp['choices'][0];pred,errors=parse(choice['message'].get('content') or '',inp,registry)
    if choice.get('finish_reason')!='stop':errors.append('finish_reason='+str(choice.get('finish_reason')))
    d.update(prediction=pred,validation_errors=errors,status='completed' if not errors else 'invalid_evidence_or_schema')
   except Exception as e:d.update(status='parse_error',parse_error=str(e))
  dump(target,d);return {'id':ident,'variant':a.variant,'replicate':a.replicate,'status':d['status']}
 with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as ex:
  for f in concurrent.futures.as_completed([ex.submit(run,r) for r in records]):print(json.dumps(f.result()),flush=True)
if __name__=='__main__':main()
