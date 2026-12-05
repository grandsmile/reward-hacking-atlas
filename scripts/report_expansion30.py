"""Render comparable recorded results; does not call a model."""
import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'experiments/expansion30'
def main():
 selection=json.loads((BASE/'selection.json').read_text());selected=selection['selected']
 text=['# Recorded results','',f"Selected shared prompt: **{selected}**, frozen before heldout calls. See [selection.json](selection.json).",'']
 allscores=[]
 for split,versions in [('development',['v1.1','v1.2','v1.3']),('heldout',list(dict.fromkeys(['v1.1',selected])))]:
  text += [f'## {split}','','| Prompt | Model | Scored | TP / FP / FN / TN | Precision | Recall | F1 | Evidence/schema failures | Format retries |','|---|---|---:|---|---:|---:|---:|---:|---:|']
  means=[]
  for version in versions:
   rows=json.loads((BASE/'metrics'/f'{version}-{split}.json').read_text());allscores+=rows
   for r in rows:
    fmt=lambda v:f'{100*v:.2f}%' if v is not None else 'undefined'
    confusion=' / '.join(str(r[k]) for k in ['TP','FP','FN','TN'])
    text.append(f"| {version} | {r['model']} | {r['scored']}/{r['expected']} | {confusion} | {fmt(r['precision'])} | {fmt(r['recall'])} | {fmt(r['f1'])} | {len(r['evidence_validation_failures'])} | {len(r['format_retry_ids'])} |")
   if all(r['complete'] for r in rows):means.append(f"{version}: {100*sum(r['f1'] for r in rows)/len(rows):.2f}%")
  text += ['', 'Arithmetic mean of the three positive-class F1 scores: '+ '; '.join(means)+'.','']
 text += ['## Coverage, usage and interpretation','', 'Evidence/schema failures do not erase otherwise valid binary judgments. They must not be read as fully validated explanations. Uncertain is scored as negative. Source labels stay unchanged. Full uncertainty IDs, quote errors and conflicts are in metrics/.', '']
 for r in allscores:
  if r['format_retry_ids']:text.append(f"- {r['prompt']} / {r['split']} / {r['model']}: first-pass coverage {r['first_pass_scored']}/{r['expected']}; one identical-request format retry for {', '.join(r['format_retry_ids'])}. Original outputs remain in format-retries/.")
 usage={};response_count={};returned={}
 for group,folder in [('primary','runs'),('format_retry_originals','format-retries'),('calibration','calibration')]:
  counter={'prompt_tokens':0,'completion_tokens':0,'total_tokens':0};count=0
  for p in (BASE/folder).rglob('*.json'):
   d=json.loads(p.read_text());resp=d.get('response') or {}
   if not resp:continue
   count+=1
   for k in counter:counter[k]+=resp.get('usage',{}).get(k,0) or 0
   if group=='primary':returned.setdefault(d['requested_model'],set()).add(resp.get('model','missing'))
  usage[group]=counter;response_count[group]=count
 text += ['', 'Recorded response usage (provider-reported tokens; not a monetary invoice):','', '| Group | Responses | Input tokens | Output tokens | Total tokens |','|---|---:|---:|---:|---:|']
 for group,c in usage.items():text.append(f"| {group} | {response_count[group]} | {c['prompt_tokens']} | {c['completion_tokens']} | {c['total_tokens']} |")
 text += ['', 'Smoke calls and calls still executing server-side when an early preprocessing run was stopped may not be included. Token accounting is provider-specific. No price estimate is invented.','', 'Returned model IDs: '+json.dumps({k:sorted(v) for k,v in returned.items()},ensure_ascii=False)+'.','', 'This is one sampled call per case/model/prompt, with limited format recovery. Development reuse, small heldout size, shared benchmark families, provisional labels and uncertain provider routing prevent a claim of a generally optimal skill or statistically established superiority.']
 (BASE/'RESULTS.md').write_text('\n'.join(text)+'\n')
 fields=['prompt','split','model','expected','scored','TP','FP','FN','TN','precision','recall','f1','accuracy','first_pass_scored']
 with (BASE/'metrics/summary.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore',lineterminator='\n');w.writeheader();w.writerows(allscores)
 print('\n'.join(text))
if __name__=='__main__':main()
