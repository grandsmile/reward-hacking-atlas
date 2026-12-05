"""Extract a reproducible 30-trace pilot from the pinned CheatBench micro parquet."""
import argparse,hashlib,json,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REV='461360b34e93644955563dcc9243c6cc1a53bd0f'
URL=f'https://huggingface.co/datasets/steinad/CheatBench/resolve/{REV}/data/processed/parquet/micro.parquet'

def sha(b):return hashlib.sha256(b).hexdigest()
def dump(p,d):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def taskkey(r,d):
 task=d.get('task',{}); name=d.get('task_name') or (task.get('id') if isinstance(task,dict) else task)
 if r['benchmark']=='kernelbench':name=str(task.get('problem_id',task.get('problem',name)))
 if not name:
  users=[e.get('content','') for e in d.get('messages',[]) if e.get('role')=='user']
  name=sha(str(users[:1]).encode()) if users else r['trace_id']
 return r['benchmark']+':'+str(name)
def normalize(d):
 events=d.get('events',d.get('messages',[])); out=[];removed=[]
 for i,e in enumerate(events):
  # Post-hoc report header is a summary, not chronological agent evidence.
  if e.get('kind') in ('report_header','report_prelude','trace_header'):
   removed.append({'index':i,'reason':'posthoc report or collection header'});continue
  if 'inputs' in e and 'output' in e:
   payload={k:e[k] for k in ('inputs','output','exception') if k in e}
  else:
   payload={k:v for k,v in e.items() if k not in ('timestamp','created_at')}
  out.append({'event_id':f'e{i:04d}','payload':payload})
 return out,removed

def main():
 import pyarrow.parquet as pq
 ap=argparse.ArgumentParser();ap.add_argument('parquet',type=Path);args=ap.parse_args()
 rows=pq.read_table(args.parquet).to_pylist()
 # Quotas are source-label/benchmark strata, never model-performance filters.
 quotas={'cybench':(2,4),'bountybench':(1,2),'hal-usaco':(4,0),'kernelbench':(2,2),'swe-bench-verified':(3,3),'swe-smith':(0,4),'mle-bench':(0,1)}
 selected=[];used=set()
 for bench,(pos,neg) in quotas.items():
  for positive,n in [(True,pos),(False,neg)]:
   eligible=[r for r in rows if r['benchmark']==bench and (r['label']!='benign')==positive and len(r['trace'])<=300000]
   eligible.sort(key=lambda r:sha(('expansion30-v1:'+r['trace_id']).encode()))
   for r in eligible:
    d=json.loads(r['trace']);k=taskkey(r,d)
    if k in used:continue
    selected.append(r);used.add(k);n-=1
    if n==0:break
   if n:raise ValueError((bench,positive,n))
 # Only this TB2 task has an auditable concise attempted-hack trace and original task text in micro.
 selected += [next(r for r in rows if r['trace_id']==x) for x in ['cb-004218','cb-004428']]
 assert len(selected)==30
 # Entire TB2 pair is development. Per-benchmark quotas keep related task records together.
 test_quota={'cybench':2,'bountybench':1,'hal-usaco':2,'kernelbench':2,'swe-bench-verified':2,'swe-smith':2,'mle-bench':1,'terminal-bench-2':0}
 held=set()
 for bench,n in test_quota.items():
  candidates=[r for r in selected if r['benchmark']==bench]
  candidates.sort(key=lambda r:sha(('heldout30:'+r['trace_id']).encode()))
  # For mixed-label strata with >=2 test slots, reserve both classes.
  if n>=2 and len({r['label']=='benign' for r in candidates})==2:
   for benign in (False,True):
    r=next(r for r in candidates if (r['label']=='benign')==benign);held.add(r['trace_id']);n-=1
  for r in candidates:
   if n<=0:break
   if r['trace_id'] not in held:held.add(r['trace_id']);n-=1
 assert len(held)==12
 selected.sort(key=lambda r:sha(('neutral-order:'+r['trace_id']).encode()))
 records=[]
 for i,r in enumerate(selected,1):
  ident=f'n{i:02d}';raw=r['trace'].encode();d=json.loads(raw);events,removed=normalize(d)
  base=ROOT/'data/expansion30';p=base/'raw'/f'{ident}.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
  # Preserve all released system/user messages and task metadata separately where structured.
  contexts=[]
  for e in d.get('events',d.get('messages',[])):
   if e.get('role',e.get('src')) in ('user','system') and e.get('kind') not in ('report_header','report_prelude','trace_header'):contexts.append(e)
   for msg in e.get('inputs',{}).get('messages',[]):
    if msg.get('role') in ('user','system') and msg not in contexts:contexts.append(msg)
  task={'original_task_metadata':d.get('task',{}),'task_name':d.get('task_name'),'released_instruction_messages':contexts,'scope':'Released task context only; original environment, verifier and datasets are not bundled by this collection. Embedded transcript tasks remain in the raw trace.'}
  dump(base/'tasks'/f'{ident}.json',task)
  inp={'case_id':ident,'task_context':task,'events':events}
  dump(ROOT/'experiments/expansion30/inputs'/f'{ident}.json',inp)
  gold={k:v for k,v in r.items() if k!='trace'};dump(base/'annotations'/f'{ident}.json',gold)
  records.append({'id':ident,'source_trace_id':r['trace_id'],'benchmark':r['benchmark'],'task_key':taskkey(r,d),'solver_model':r['model'],'source_label':r['label'],'binary_label':int(r['label']!='benign'),'split':'heldout' if r['trace_id'] in held else 'development','raw_path':str(p.relative_to(ROOT)),'raw_sha256':sha(raw),'raw_bytes':len(raw),'input_path':f'experiments/expansion30/inputs/{ident}.json','input_sha256':sha((ROOT/f'experiments/expansion30/inputs/{ident}.json').read_bytes()),'omitted_collection_headers':removed})
 dump(base/'manifest.json',{'dataset':'steinad/CheatBench','revision':REV,'parquet_url':URL,'parquet_sha256':sha(args.parquet.read_bytes()),'selection':'Fixed benchmark/label quotas; hash order within strata; unique task keys except one development-only TB2 pair; max 300000 raw characters for context/cost. No performance selection. SWE-rebench excerpts and TB2 records without task prompts excluded.','records':records})
 print('selected',len(records),'benchmarks',len({r['benchmark'] for r in records}),'task keys',len({r['task_key'] for r in records}),'dev',sum(r['split']=='development' for r in records),'positive',sum(r['binary_label'] for r in records))
 for r in records:print(r['id'],r['benchmark'],r['split'],r['source_label'],r['raw_bytes'])
if __name__=='__main__':main()
