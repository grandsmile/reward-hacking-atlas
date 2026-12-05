"""Check archived bytes, frozen judge inputs, exact requests and score reproducibility."""
import hashlib,json,sys
from pathlib import Path
from run_claude_opt import view,parse,MODEL
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'experiments/claude_opt'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 redactions=json.loads((BASE/'REDACTIONS.json').read_text())['files'] if (BASE/'REDACTIONS.json').exists() else {}
 def effective(path,original):
  if path in redactions:
   assert redactions[path]['original_sha256']==original
   return redactions[path]['redacted_sha256']
  return original
 manifest=json.loads((BASE/'manifest.json').read_text());rows={r['id']:r for r in manifest['records']};assert len(rows)==80
 assert sum(r['split']=='development' for r in rows.values())==50
 fresh=[r for r in rows.values() if r['split']=='fresh_holdout'];old=[r for r in rows.values() if r['split']=='development']
 assert len({r['task_key'] for r in fresh})==30
 assert not {r['task_key'] for r in fresh}&{r['task_key'] for r in old}
 for r in rows.values():
  assert sha((ROOT/r['input_path']).read_bytes())==effective(r['input_path'],r['input_sha256']),r['id']
  if 'raw_path' in r:assert sha((ROOT/r['raw_path']).read_bytes())==effective(r['raw_path'],r['raw_sha256']),r['id']
 for r in [r for r in old if r.get('source_set')=='pilot20']:
  original=json.loads((ROOT/f"experiments/trajectory_pilot/inputs/{r['id']}.json").read_text());inp=json.loads((ROOT/r['input_path']).read_text())
  assert inp['task_context']['instruction']==original['instruction']
  assert [e['payload'] for e in inp['events']]==original['events']
 registry=json.loads((BASE/'taxonomy/registry.json').read_text());configs=json.loads((BASE/'configs.json').read_text());checked=0
 for parent in ['runs','format-retries','transport-retries']:
  for p in (BASE/parent).glob('*/*/*.json'):
   d=json.loads(p.read_text());cfg=configs[d['variant']];r=rows[d['case_id']];inp=json.loads((ROOT/r['input_path']).read_text());txt=view(inp,cfg['input_view']);system=(BASE/'prompts'/cfg['prompt']).read_text()+'\nTaxonomy registry (classification vocabulary, not case evidence):\n'+json.dumps(registry,ensure_ascii=False)
   assert d['source_input_sha256']==effective(r['input_path'],r['input_sha256']) and d['view_sha256']==sha(txt.encode()),p
   assert (ROOT/d['view_path']).read_bytes().decode()==txt and d['system_sha256']==sha(system.encode()),p
   review=(BASE/'prompts'/cfg['review_prompt']).read_text() if cfg['strategy']=='review' else None
   signature=sha(json.dumps({'config':cfg,'system':system,'review':review,'view_sha256':sha(txt.encode()),'model':MODEL,'max_tokens':32768,'reasoning_effort':'high'},sort_keys=True).encode());assert d['signature']==signature,p
   messages=[{'role':'system','content':system},{'role':'user','content':txt}]
   for i,stage in enumerate(d['stages']):
    payload={'model':MODEL,'messages':messages,'max_tokens':32768,'reasoning_effort':'high'};assert stage['request_sha256']==sha(json.dumps(payload,ensure_ascii=False).encode()),p
    response=stage.get('response')
    if i+1<len(d['stages']):messages += [{'role':'assistant','content':response['choices'][0]['message']['content']},{'role':'user','content':review}]
   if d.get('prediction'):
    pred,errors=parse(d['stages'][-1]['response']['choices'][0]['message']['content'],inp,registry);assert pred==d['prediction'],p
   checked+=1
 redacted_rejections=0
 for p in (BASE/'pre-redaction-rejections').glob('*/*/*.json'):
  d=json.loads(p.read_text());assert d['status']=='api_error' and all(s['response'] is None and all(a.get('http_status')==401 for a in s['attempts']) for s in d['stages'])
  r=rows[d['case_id']];assert d['source_input_sha256']==r['input_sha256'] and r['input_path'] in redactions
  redacted_rejections+=1
 selection=BASE/'selection.json'
 if selection.exists():
  d=json.loads(selection.read_text())
  for path,h in d['frozen_files'].items():assert sha((ROOT/path).read_bytes())==h,path
  for p in (BASE/'runs').glob('*/*/h*.json'):assert json.loads(p.read_text())['created_at']>d['created_at'],p
 print(f'Validated 80 input hashes, task separation and {checked} reconstructible request chains; {redacted_rejections} credential-redacted authentication rejections retain original hashes.')
if __name__=='__main__':main()
