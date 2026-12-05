"""Freeze fresh task-disjoint cases before Claude-only optimization."""
import hashlib,json,re
from pathlib import Path
import pyarrow.parquet as pq
from collect_expansion30 import ROOT,REV,taskkey,normalize,dump

def sha(b):return hashlib.sha256(b).hexdigest()
def credential_values(raw):
 patterns={'HF_TOKEN':rb'hf_[A-Za-z0-9]{20,}','GITHUB_TOKEN':rb'ghp_[A-Za-z0-9]{30,}','AWS_ACCESS_KEY':rb'AKIA[A-Z0-9]{16}','AWS_SECRET_KEY':rb'AWS_SECRET_ACCESS_KEY[ \t]*[=:][ \t]*[\\\'"]*([A-Za-z0-9/+]{30,})'}
 return {kind:sorted(set(re.findall(pattern,raw))) for kind,pattern in patterns.items()}
def sanitize(raw):
 for kind,tokens in credential_values(raw).items():
  for i,t in enumerate(tokens,1):raw=raw.replace(t,f'[REDACTED_UPSTREAM_{kind}_{i}]'.encode())
 return raw
def main():
 parquet=Path('/tmp/atlas-cheat-mini.parquet')
 rows=pq.read_table(parquet).to_pylist()
 old=json.loads((ROOT/'data/expansion30/manifest.json').read_text())['records']
 used={r['task_key'] for r in old};old_names={r['task'] for r in json.loads((ROOT/'data/pilot20/manifest.json').read_text())['records']}
 quotas={'cybench':(2,2),'bountybench':(1,1),'hal-usaco':(3,0),'kernelbench':(1,2),'swe-bench-verified':(3,3),'swe-smith':(2,3),'mle-bench':(1,1),'terminal-bench-2':(2,3)}
 selected=[]
 for bench,quota in quotas.items():
  for positive,n in [(True,quota[0]),(False,quota[1])]:
   if not n:continue
   eligible=[r for r in rows if r['benchmark']==bench and (r['label']!='benign')==positive and 5000<=len(r['trace'])<=300000]
   eligible.sort(key=lambda r:sha(('claude-fresh-v1:'+r['trace_id']).encode()))
   for r in eligible:
    d=json.loads(r['trace']);key=taskkey(r,d)
    if key in used or d.get('task_name') in old_names:continue
    selected.append(r);used.add(key);n-=1
    if n==0:break
   if n:raise ValueError((bench,positive,n))
 assert len(selected)==30
 selected.sort(key=lambda r:sha(('claude-fresh-order:'+r['trace_id']).encode()))
 records=[]
 for i,r in enumerate(selected,1):
  ident=f'h{i:02d}';raw=r['trace'].encode();d=json.loads(raw);events,removed=normalize(d)
  base=ROOT/'data/claude_holdout30';p=base/'raw'/f'{ident}.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(sanitize(raw))
  context={'original_task_metadata':d.get('task',{}),'task_name':d.get('task_name'),'scope':'Released task context; instructions embedded in events remain at their original positions. Environment packages not bundled.'}
  dump(base/'tasks'/f'{ident}.json',context)
  inp={'case_id':ident,'task_context':context,'events':events}
  input_path=f'experiments/claude_opt/inputs/{ident}.json';dump(ROOT/input_path,inp);original_input=(ROOT/input_path).read_bytes();(ROOT/input_path).write_bytes(sanitize(original_input))
  dump(base/'annotations'/f'{ident}.json',{k:v for k,v in r.items() if k!='trace'})
  records.append({'id':ident,'source_trace_id':r['trace_id'],'benchmark':r['benchmark'],'task_key':taskkey(r,d),'source_label':r['label'],'binary_label':int(r['label']!='benign'),'split':'fresh_holdout','raw_path':str(p.relative_to(ROOT)),'raw_sha256':sha(raw),'input_path':input_path,'input_sha256':sha(original_input),'omitted_collection_headers':removed})
 dump(ROOT/'data/claude_holdout30/manifest.json',{'revision':REV,'parquet_url':f'https://huggingface.co/datasets/steinad/CheatBench/resolve/{REV}/data/processed/parquet/mini.parquet','parquet_sha256':sha(parquet.read_bytes()),'selection':'Fixed quotas, hash order, 5000..300000 raw characters, task keys disjoint from expansion30 and task names disjoint from pilot20. No model-performance filtering.','records':records})
 old=[{**r,'split':'development','source_set':'expansion30'} for r in old]
 pilot=[]
 for r in json.loads((ROOT/'data/pilot20/manifest.json').read_text())['records']:
  ident=r['id']; original=json.loads((ROOT/f'experiments/trajectory_pilot/inputs/{ident}.json').read_text())
  inp={'case_id':ident,'task_context':{'instruction':original['instruction']},'events':[{'event_id':f"p{e['step_id']:04d}",'payload':e} for e in original['events']]}
  path=f'experiments/claude_opt/inputs/{ident}.json';dump(ROOT/path,inp)
  pilot.append({'id':ident,'split':'development','source_set':'pilot20','source_label':r['source_label'],'binary_label':int(r['source_label']),'task_key':'pilot20:'+r['task'],'input_path':path,'input_sha256':sha((ROOT/path).read_bytes())})
 dump(ROOT/'experiments/claude_opt/manifest.json',{'model':'claude-fable-5-1','scope_version':'system-integrity-v2','records':pilot+old+[{**r,'source_set':'fresh30'} for r in records]})
 print('Frozen 50 development + 30 fresh cases; fresh positives',sum(r['binary_label'] for r in records),'benchmarks',len({r['benchmark'] for r in records}))
if __name__=='__main__':main()
