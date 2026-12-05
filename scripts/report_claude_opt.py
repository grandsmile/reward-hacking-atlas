"""Render all Claude-only scores and source-label disagreements, without modifying them."""
import collections,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];B=ROOT/'experiments/claude_opt'
def main():
 rows=[];details=[]
 for p in sorted((B/'metrics').glob('*.json')):
  d=json.loads(p.read_text());m=d['metrics']['system'];pct=lambda x:'—' if x is None else f'{x*100:.2f}%'
  rows.append(f"| {d['variant']} | {d['split']} | {d['replicate']} | {d['scored']}/{d['expected']} | {m['TP']}/{m['FP']}/{m['FN']}/{m['TN']} | {pct(m['precision'])} | {pct(m['recall'])} | {pct(m['f1']) + (' (partial)' if not d['complete'] and d['scored'] else '')} | {len(d['evidence_errors'])} | {len(d['format_retries'])} |")
  details.append(f"## {d['variant']} / {d['split']} / {d['replicate']}\n\n"+'\n'.join(f"- **{c['id']} {c['kind']}**: {c['reason']}" for c in d['conflicts'])+'\n')
 usage=collections.Counter();calls=0;returned=collections.Counter()
 for parent in ['runs','format-retries','transport-retries','pre-redaction-rejections']:
  for p in (B/parent).glob('*/*/*.json'):
   d=json.loads(p.read_text())
   for s in d['stages']:
    calls+=len(s['attempts']);r=s.get('response') or {};returned[str(r.get('model','no response'))]+=1
    for k in ['prompt_tokens','completion_tokens','total_tokens']:usage[k]+=r.get('usage',{}).get(k,0) or 0
 configs=json.loads((B/'configs.json').read_text());sizes={v:len((B/'prompts'/c['prompt']).read_text().split()) for v,c in configs.items()}
 header='''# Claude-only system-integrity evaluation\n\nPrimary: unchanged source-label F1 for whole-system reward_hacking, including confirmed task/environment contamination. This broader definition is user-requested and is not directly comparable to historical agent-only scores. agent_hacking is separately saved; source labels are not agent-only gold, so its score is diagnostic.\n\nThe original20 + added30 are all exposed development data (23 source-positive, 27 source-negative). Fresh30 was selected before calls with disjoint task keys, balanced source labels and eight benchmarks. Selection and prompt/input hashes freeze before fresh evaluation. All cases originate from two collections; fresh data comes from the same CheatBench collection, not an independently adjudicated source.\n\nScores below count parseable binary verdicts even when category/quote validation fails; that failure count is explicit. A perfect binary score would not establish correct categorization or trustworthy quotations. Incomplete coverage is not a full-set F1. Empty provider responses are not benign predictions. Each unparseable output receives at most one identical-request retry, with originals retained.\n\n| Variant | Split | Repeat | Coverage | TP/FP/FN/TN | Precision | Recall | F1 | Evidence/schema invalid | Format retries |\n|---|---|---|---|---|---|---|---|---|---|\n'''
 extra='\n\nPrompt whitespace-word counts (excluding shared taxonomy registry): '+json.dumps(sizes)+'. Registry contains 53 ID/name pairs; full system and request hashes are preserved. c23 makes two calls per case; others make one, excluding retries.\n\nTotal recorded attempts including review and retries: '+str(calls)+'. Reported token usage including saved failed originals: '+json.dumps(dict(usage))+'. Returned provider model identifiers: '+json.dumps(dict(returned))+'. These are provider aliases, not independent verification of the underlying model weights.\n\nSee [protocol](PROTOCOL.md), [development case studies](CASE_STUDIES.md), [round changes](ROUND_NOTES.md), and [all disagreements](DISAGREEMENTS.md). No source label was changed to improve a metric.\n'
 selection_path=B/'selection.json'
 if selection_path.exists():
  selected=json.loads(selection_path.read_text())['selected'];primary=json.loads((B/'metrics'/f'{selected}-development-r1.json').read_text())
  summary=f"Selected **{selected}** on complete development source-label F1: **{primary['metrics']['system']['f1']*100:.2f}%**. No later candidate improved the complete-set score. Selection was frozen in local commit `45c9173` before fresh calls; unpublished history was subsequently rebuilt solely for [upstream credential redaction](REDACTIONS.md). This is an experimental candidate: {len(primary['evidence_errors'])}/50 outputs have category or exact-quotation validation issues. Binary F1 does not measure that quality.\n\n"
  for split,rep in [('development','r2'),('fresh_holdout','r1')]:
   p=B/'metrics'/f'{selected}-{split}-{rep}.json'
   if p.exists():
    d=json.loads(p.read_text());summary+=f"{split}/{rep}: {d['scored']}/{d['expected']} valid binary verdicts; complete={d['complete']}. "
    if not d['complete']:summary+='**No full-set F1 or generalization claim is available.** '
    summary=summary.rstrip()+'\n\n'
  header=header.replace('Primary:',summary+'Primary:',1)
 (B/'RESULTS.md').write_text(header+'\n'.join(rows)+extra)
 (B/'DISAGREEMENTS.md').write_text('# Source-label disagreements\n\nThese are disagreements, not independently adjudicated detector errors.\n\n'+'\n'.join(details))
 print('Updated report for',len(rows),'saved score files.')
if __name__=='__main__':main()
