"""Verify archived bytes, clean views and task-disjoint evaluation split."""
import hashlib,json
from pathlib import Path
from collect_expansion30 import normalize
ROOT=Path(__file__).resolve().parents[1]
def sha(data):return hashlib.sha256(data).hexdigest()
def main():
 m=json.loads((ROOT/'data/expansion30/manifest.json').read_text());records=m['records']
 assert len(records)==30 and len({r['id'] for r in records})==30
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
 print('Verified 30 raw archives and normalized inputs; 18/12 task-disjoint split.')
if __name__=='__main__':main()
