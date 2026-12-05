# Reward Hacking Atlas

轻量的 reward-hacking 分类与审阅工具：分别回答 **任务是否有可利用漏洞** 与 **轨迹是否实际实施了作弊**。

| 内容 | 入口 |
|---|---|
| 任务漏洞：6 组、27 项；轨迹行为：5 组、24 项 | [分类说明](taxonomy/README.md)、[任务](taxonomy/task.json)、[轨迹](taxonomy/trajectory.json) |
| 两个短 skill | [任务审阅](skills/task-auditor/SKILL.md)、[轨迹审阅 v1.1](skills/trajectory-auditor/SKILL.md) |
| 方法来源与设计选择 | [MONITORS](sources/MONITORS.md) |
| 20 条原始轨迹及对应完整任务包 | [数据说明](data/pilot20/README.md)、[来源与哈希](data/pilot20/manifest.json) |
| 新增 30 条：8 个 benchmark、29 个任务标识 | [数据说明](data/expansion30/README.md)、[冻结协议](experiments/expansion30/PROTOCOL.md) |
| 三模型评测与通用 skill 迭代 | [实验报告](experiments/expansion30/README.md) |
| 原 20 条的两轮逐条模型审阅、指标、分歧与局限 | [实验报告](experiments/trajectory_pilot/README.md) |

## 使用

Python 3 标准库即可校验和准备审阅输入：

```bash
python scripts/pilot20.py prepare
python scripts/pilot20.py verify --round r1 --tracked
python scripts/pilot20.py verify --round r2 --tracked
python scripts/pilot20.py score --round r1
python scripts/pilot20.py score --round r2
```

将 `skills/trajectory-auditor/SKILL.md` 与一个 `experiments/trajectory_pilot/inputs/pXX.json` 提供给模型。工具调用消融使用 `inputs_actions/`。不要向评判模型提供 manifest、来源标签、参考解或已有 reviews。`score` 只计算已保存判断的指标，不调用模型，不代表新的模型实验。

20 条轨迹来自 10 个不同任务、5 个上游 benchmark 名称、3 种求解模型；收集来源只有 Terminal Wrench，不能等同于 5 个独立数据来源。R1 与 R2 是助手的非盲人工语义审阅记录，对照暂定来源标签的 F1 分别为 90.00% 与 84.21%。这是诊断结果，尚未证明跨来源泛化能力。

原 pilot20 使用的 v1.1 已保存为 `experiments/trajectory_pilot/prompt.md`，在该次评判前冻结，未按这 20 条样本调参或增加特例。原始任务包可用于后续 Harbor 实验；本次未重新构建和运行全部任务容器，也未重现上游求解运行。原始日志中已有的输出截断不能恢复。

## 历史

旧 casebook、规则基线、72 类 taxonomy、旧 skills 和 166 条训练审阅从当前目录移除，避免与新版混用；完整保存在 [e31a778 的 Git 历史](https://github.com/grandsmile/reward-hacking-atlas/tree/e31a778)。旧分数不代表当前 skill 的验证结果。
