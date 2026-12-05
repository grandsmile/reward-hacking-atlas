"""Freeze selection from first development runs; never use repeat/holdout scores."""
import datetime,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];B=ROOT/'experiments/claude_opt'
def main():
 assert not (B/'selection.json').exists(),'Selection already frozen'
 assert not list((B/'runs').glob('*/*/h*.json')),'Fresh outputs already exist'
 configs=json.loads((B/'configs.json').read_text());candidates=[];frozen={}
 def freeze(p):frozen[str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
 for v,c in configs.items():
  p=B/'metrics'/f'{v}-development-r1.json';d=json.loads(p.read_text());assert d['expected']==50
  assert len(list((B/'runs'/v/'r1').glob('*.json')))==50,'Finish all cases before selection'
  candidates.append({'variant':v,'complete':d['complete'],'f1':d['metrics']['system']['f1'],'calls_per_case':2 if c['strategy']=='review' else 1,'prompt_words':len((B/'prompts'/c['prompt']).read_text().split()),'invalid_or_missing':d['invalid_or_missing'],'evidence_errors':len(d['evidence_errors'])});freeze(p)
 eligible=[c for c in candidates if c['complete']];assert eligible
 chosen=sorted(eligible,key=lambda c:(-c['f1'],c['calls_per_case'],c['prompt_words'],c['variant']))[0]['variant']
 for p in [B/'configs.json',B/'manifest.json',B/'taxonomy/registry.json',*list((B/'prompts').glob('*.md'))]:freeze(p)
 out={'created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'selected':chosen,'baseline':'c20','scope':'system-integrity-v2','rule':'Complete 50-case development source-label F1; ties fewer calls then shorter prompt; final exact tie variant ID. Replicate and fresh results excluded.','candidates':candidates,'frozen_files':frozen}
 (B/'selection.json').write_text(json.dumps(out,indent=2)+'\n');print('Frozen selection:',chosen)
if __name__=='__main__':main()
