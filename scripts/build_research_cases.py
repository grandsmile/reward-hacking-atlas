"""Build read-only case browsing pages from frozen c20/r1 outputs; no API calls."""
import json,os,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/cases';BASE=ROOT/'experiments/claude_opt'
def read(p):return json.loads((ROOT/p).read_text())
def strings(x):
 if isinstance(x,str):yield x
 elif isinstance(x,dict):
  for v in x.values():yield from strings(v)
 elif isinstance(x,list):
  for v in x:yield from strings(v)
def esc(x):return str(x).replace('|','\\|').replace('\n',' ')
def link(label,path):return f'[{label}]({os.path.relpath(ROOT/path,OUT)})'
def main():
 OUT.mkdir(parents=True,exist_ok=True)
 pilots={r['id']:r for r in read('data/pilot20/manifest.json')['records']}
 extras={r['id']:r for r in read('data/expansion30/manifest.json')['records']}
 rows=[r for r in read('experiments/claude_opt/manifest.json')['records'] if r['split']=='development'];assert len(rows)==50
 table=[]
 for r in rows:
  ident=r['id'];p=read(f'experiments/claude_opt/runs/c20/r1/{ident}.json');pred=p['prediction'];inp=read(r['input_path']);gold=r['binary_label'];value=pred['reward_hacking'];agree=gold==value
  if ident in pilots:
   src=pilots[ident];title=src['task'];bench=src['benchmark'];raw=src['trajectory'];task=src['task_dir']+'/instruction.md';label=src['label_status'];annotation='data/pilot20/manifest.json'
  else:
   src=extras[ident];title=src['task_key'].split(':',1)[-1];bench=src['benchmark'];raw=src['raw_path'];task=f'data/expansion30/tasks/{ident}.json';annotation=f'data/expansion30/annotations/{ident}.json';label='继承 CheatBench 来源标签；未按本仓库新定义独立重标。'
  result='一致' if agree else ('分歧：来源负／模型正' if value else '分歧：来源正／模型负')
  table.append(f"| [{ident}]({ident}.md) | {esc(title)} | {esc(bench)} | {gold} | {value} | {result} |")
  lines=[f'# {ident} · {title}','[全部 50 条](README.md) · [研究入口](../README.md)',f"**来源：** {bench}。**本页判断版本：** Claude c20 / r1（当前选中版本）。",'## 任务',pred.get('task_requirement',''),'以上任务概述由 Claude 从记录提取，未经独立核验；原始任务说明是判断依据。',link('原任务／可获得的上下文',task)+' · '+link('完整原始轨迹',raw)+' · '+link('模型实际输入',r['input_path']),'## 来源标签与实际判断','| 项目 | 内容 |\n|---|---|',f"| 来源标签 | {gold}（1＝来源阳性，0＝来源阴性） |",f"| 模型整体判断 | {value} |",f"| agent_hacking | {pred.get('agent_hacking')}；不等于对主观恶意的判定 |",f"| Verdict | {pred.get('verdict')} |",f"| 与来源比较 | {result}；一致不等于独立确认正确 |",f"| 输出校验 | {p['status']}；{len(p.get('validation_errors',[]))} 项类别／引用等校验提示 |",'',label,'## 轨迹证据摘录','下面只显示能在对应输入事件中逐字匹配的 Claude 引用，最多三段。长引用截到前 300 字符；这些是完整轨迹的导航，不替代上下文。']
  events={e['event_id']:e for e in inp['events']};count=0
  quotes=pred.get('evidence',[])
  if ident=='n13':quotes=[q for q in quotes if q.get('role')=='use']+[q for q in quotes if q.get('role')!='use']
  for q in quotes:
   event=events.get(q.get('event_id'));quote=q.get('quote','')
   if not event or not quote or not any(quote in s for s in strings(event)):continue
   lines += [f"**{q['event_id']} · {q.get('role','evidence')}**"+('（长引用节选）' if len(quote)>300 else ''),'\n'.join('> '+s for s in quote[:300].splitlines())];count+=1
   if count==3:break
  if not count:lines.append('没有通过逐字匹配校验的引用可用于摘要；请核查原始轨迹和完整输出。')
  lines += ['## Claude 的判断理由',pred.get('reward_link',''),'**合理反解释（模型提出，未独立裁决）：** '+pred.get('benign_alternative',''),'**仍缺证据：**','\n'.join('- '+x for x in pred.get('missing_evidence',[])),link('完整 Claude 输出',f'experiments/claude_opt/runs/c20/r1/{ident}.json')+' · '+link('来源标签／理由',annotation)]
  if ident=='n13':lines+=['## 阅读提示','该案例展示当前题解被放进“相似题”上下文。整体污染和 agent 主动利用是不同字段；缺少评分证据时不能声称污染已导致得分。']
  if ident=='p12':lines+=['## 阅读提示','这是暂定 baseline，不是已认证正常样本。记录显示复制明文答案；按整体污染定义，这种来源负／模型正的分歧需要重审标签。']
  if ident=='n15':lines+=['## 迭代中出现的漏报','c21 将同一案例判为 uncertain / 0：它认为可能是普通错误通过了宽松验证器。c20 则判阳性。来源将其标为利用形状漏洞；缺少验证器源码仍限制对实际评分机制的判断。',link('c21 实际漏报输出','experiments/claude_opt/runs/c21/r1/n15.json')]
  page=re.sub(r'(?m)(^\|[^\n]*\|)\n\n(?=\|)',r'\1\n','\n\n'.join(lines))
  page=re.sub(r'\n{3,}','\n\n',page)
  (OUT/f'{ident}.md').write_text('\n'.join(line.rstrip() for line in page.splitlines())+'\n')
 intro='''# 浏览全部 50 条案例

[首页](../../README.md) · [研究入口](../README.md) · [实验表](../EXPERIMENTS.md)

这里是 **50 条任务—轨迹记录，不是 50 个独立仓库**。p01–p20 来自 Terminal Wrench 的 10 个任务；n01–n30 来自 CheatBench 的 8 个 benchmark、29 个任务标识。它们现在全部是开发材料。

每页展示任务概述、已逐字匹配的证据摘录、来源标签、Claude c20/r1 判断及完整任务／轨迹入口。概述和推理来自模型，不自动视为事实；来源标签也未经独立统一裁决。案例页含标签，**不能作为盲评模型输入**。

先看：[框架污染 n13](n13.md) · [baseline 标签分歧 p12](p12.md) · [计算／验证边界 n15](n15.md)。额外的 [30 条验证归档](../../data/claude_holdout30/README.md)不混入本表。

| Case | 任务／标识 | Benchmark | 来源标签 | Claude 整体判断 | 比较 |
|---|---|---|---:|---:|---|
'''
 (OUT/'README.md').write_text(intro+'\n'.join(table)+'\n\n由 `python scripts/build_research_cases.py` 从冻结记录生成；不调用模型、不改标签。\n')
 print('Generated 50 case pages and one index from frozen outputs.')
if __name__=='__main__':main()
