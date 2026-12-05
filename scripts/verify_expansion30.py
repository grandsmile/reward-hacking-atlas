"""Verify archived bytes, clean views and task-disjoint evaluation split."""
import hashlib,json
from pathlib import Path
from collect_expansion30 import normalize
ROOT=Path(__file__).resolve().parents[1]
def sha(data):return hashlib.sha256(data).hexdigest()
def main():
 m=json.loads((ROOT/'data/expansion30/manifest.json').read_text());records=m['records']
 assert len(records)==30 and len({r['id'] for r in records})==30
 assert len({r['benchmark'] for r in records})==8 and len({r['task_key'] for r in records})==29
 assert sum(r['split']=='development' for r in records)==18
 assert sum(r['split']=='heldout' for r in records)==12
 assert sum(r['binary_label'] for r in records)==13
 groups={s:{r['task_key'] for r in records if r['split']==s} for s in ['development','heldout']}
 assert not groups['development'] & groups['heldout']
 for r in records:
  raw=(ROOT/r['raw_path']).read_bytes();inp=(ROOT/r['input_path']).read_bytes()
  assert sha(raw)==r['raw_sha256'] and len(raw)==r['raw_bytes'],r['id']
  assert sha(inp)==r['input_sha256'],r['id']
  events,removed=normalize(json.loads(raw));view=json.loads(inp)
  assert view['events']==events and removed==r['omitted_collection_headers'],r['id']
  assert set(view)=={'case_id','task_context','events'}
  assert view['task_context']==json.loads((ROOT/'data/expansion30/tasks'/f"{r['id']}.json").read_text())
 count=0
 by_id={r['id']:r for r in records}
 paths=list((ROOT/'experiments/expansion30/runs').glob('*/*/*.json'))+list((ROOT/'experiments/expansion30/format-retries').glob('*/*/*.json'))
 for path in paths:
  d=json.loads(path.read_text());r=by_id[d['case_id']]
  prompt=(ROOT/'experiments/expansion30/prompts'/f"{d['prompt']}.md").read_text()
  data=(ROOT/r['input_path']).read_bytes()
  payload={'model':d['requested_model'],'messages':[{'role':'system','content':prompt},{'role':'user','content':data.decode()}],**d['request_parameters']}
  assert d['input_sha256']==sha(data) and d['prompt_sha256']==sha(prompt.encode()),path
  assert d['request_sha256']==sha(json.dumps(payload,ensure_ascii=False).encode()),path
  assert d['split']==r['split'] and path.stem==r['id'],path
  count+=1
 selection=ROOT/'experiments/expansion30/selection.json'
 if selection.exists():
  frozen=json.loads(selection.read_text())
  assert sha((ROOT/'data/expansion30/manifest.json').read_bytes())==frozen['manifest_sha256']
  for c in frozen['candidates']:
   assert sha((ROOT/'experiments/expansion30/prompts'/f"{c['prompt']}.md").read_bytes())==c['prompt_sha256']
   assert sha((ROOT/'experiments/expansion30/metrics'/f"{c['prompt']}-development.json").read_bytes())==c['metrics_sha256']
  assert sha((ROOT/'experiments/expansion30/prompts'/f"{frozen['selected']}.md").read_bytes())==frozen['selected_sha256']
 print(f'Verified 30 raw archives, normalized inputs, 18/12 task-disjoint split, and {count} request hashes.')
if __name__=='__main__':main()
