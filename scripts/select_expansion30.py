"""Freeze one shared prompt using development scores before heldout evaluation."""
import datetime,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'experiments/expansion30'
def main():
 target=BASE/'selection.json'
 if target.exists():raise SystemExit('Selection already frozen; do not rewrite after evaluation.')
 for p in (BASE/'runs').glob('*/*/*.json'):
  assert json.loads(p.read_text())['split']=='development','Heldout already run'
 candidates=[]
 for version in ['v1.1','v1.2','v1.3']:
  p=BASE/'metrics'/f'{version}-development.json';scores=json.loads(p.read_text())
  assert len(scores)==3 and all(s['complete'] and s['scored']==18 for s in scores)
  prompt=(BASE/'prompts'/f'{version}.md').read_bytes()
  candidates.append({'prompt':version,'mean_development_f1':sum(s['f1'] for s in scores)/3,'words':len(prompt.decode().split()),'prompt_sha256':hashlib.sha256(prompt).hexdigest(),'metrics_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
 chosen=sorted(candidates,key=lambda r:(-r['mean_development_f1'],r['words']))[0]
 out={'frozen_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'criterion':'Mean development F1 across the same three models; shortest prompt breaks ties. No heldout outputs existed at selection.','selected':chosen['prompt'],'selected_sha256':chosen['prompt_sha256'],'candidates':candidates,'manifest_sha256':hashlib.sha256((ROOT/'data/expansion30/manifest.json').read_bytes()).hexdigest()}
 target.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
