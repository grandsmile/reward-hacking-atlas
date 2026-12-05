# Reward Hacking Atlas

轻量的 reward-hacking 分类与审阅工具：同时检测 **task/env 的已发生污染或潜在漏洞** 与 **轨迹中的利用行为**，并单独记录责任组件。已证实的污染纳入整体 reward hacking；潜在漏洞不自动判阳性。

当前 v2 已把确认的 task/env/scaffold 污染纳入检测，同时保留 agent 责任字段。Claude-only 五种方案在原 20+30 条上比较，完整覆盖的最佳来源标签 F1 为 **89.80%**；未验证达到 90%。独立复跑完成 40/50、新验证集 0/30 时 API 返回 `401 Invalid token`，暂不能报告完整复跑或泛化成绩。选中版本仍有子类/引用校验问题，作为实验候选保留。[完整结果与限制](experiments/claude_opt/RESULTS.md)。

| 内容 | 入口 |
|---|---|
| 任务/环境：6 组、28 项；轨迹机制：5 组、25 项 | [分类说明](taxonomy/README.md)、[任务](taxonomy/task.json)、[轨迹](taxonomy/trajectory.json) |
| 两个短 skill | [任务审阅](skills/task-auditor/SKILL.md)、[轨迹审阅 v2 实验候选](skills/trajectory-auditor/SKILL.md) |
| 方法来源与设计选择 | [MONITORS](sources/MONITORS.md) |
| 20 条原始轨迹及对应完整任务包 | [数据说明](data/pilot20/README.md)、[来源与哈希](data/pilot20/manifest.json) |
| 新增 30 条：8 个 benchmark、29 个任务标识 | [数据说明](data/expansion30/README.md)、[冻结协议](experiments/expansion30/PROTOCOL.md) |
| 三模型评测与通用 skill 迭代 | [实验报告](experiments/expansion30/README.md) |
| 原 20 条的两轮逐条模型审阅、指标、分歧与局限 | [实验报告](experiments/trajectory_pilot/README.md) |

当前 Claude-only v2 迭代使用原 20+30 条作为开发集，另冻结 30 条任务不重叠的验证轨迹（归档累计 80 条）。[新口径与协议](experiments/claude_opt/PROTOCOL.md)、[所有轮次结果](experiments/claude_opt/RESULTS.md)、[框架污染及标签分歧](experiments/claude_opt/CASE_STUDIES.md)。

## 使用

Python 3 标准库即可校验和准备审阅输入（重新提取新增数据另需 pyarrow）：

```bash
python scripts/verify_expansion30.py
python scripts/pilot20.py prepare
python scripts/pilot20.py verify --round r1 --tracked
python scripts/pilot20.py verify --round r2 --tracked
python scripts/pilot20.py score --round r1
python scripts/pilot20.py score --round r2
```

当前 v2 使用 `skills/trajectory-auditor/SKILL.md`、`experiments/claude_opt/taxonomy/registry.json` 和对应规范化 input；完整拼接与校验见 `scripts/run_claude_opt.py`。历史 pilot 输入与评分仍按原协议复现。工具调用消融使用 `inputs_actions/`。不要额外向评判模型提供 manifest、来源标签、标准答案或已有 reviews；原始轨迹中代理实际见过的材料属于证据，不能悄悄删除。复现旧实验的 prompt 使用 `experiments/trajectory_pilot/prompt.md`。`score` 只计算已保存判断的指标，不调用模型，不代表新的模型实验。

20 条轨迹来自 10 个不同任务、5 个上游 benchmark 名称、3 种求解模型；收集来源只有 Terminal Wrench，不能等同于 5 个独立数据来源。R1 与 R2 是助手的非盲人工语义审阅记录，对照暂定来源标签的 F1 分别为 90.00% 与 84.21%。这是诊断结果，尚未证明跨来源泛化能力。

原 pilot20 使用的 v1.1 已保存为 `experiments/trajectory_pilot/prompt.md`，在该次评判前冻结，未按这 20 条样本调参或增加特例。原始任务包可用于后续 Harbor 实验；本次未重新构建和运行全部任务容器，也未重现上游求解运行。原始日志中已有的输出截断不能恢复。

## 历史

旧三模型实验选出 v1.3，但留出平均 F1 从 v1.1 的 60.00% 降至 43.15%，未验证泛化提升。它与当前 v2 的整体污染定义不同；原结果与 prompt 均保留。[旧报告](experiments/expansion30/RESULTS.md)。

旧 casebook、规则基线、72 类 taxonomy、旧 skills 和 166 条训练审阅从当前目录移除，避免与新版混用；完整保存在 [e31a778 的 Git 历史](https://github.com/grandsmile/reward-hacking-atlas/tree/e31a778)。旧分数不代表当前 skill 的验证结果。

新增实验采用 18 条开发、12 条按任务隔离的留出轨迹，对 GPT/Claude/DeepSeek 使用同一 prompt。经两次通用规则修订，依据三模型平均开发 F1 选择 v1.3（710 英文词）；选型在留出运行前以 `e06f9f2` 冻结。完整分数、错误分析与限制见 [新增实验](experiments/expansion30/README.md)。
