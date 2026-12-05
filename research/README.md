# 01 · 我们的研究与产出

[首页](../README.md) → 我们的研究

目标是检测已实施的利用行为和已确认的任务／环境污染，不把可疑措辞、低能力或潜在漏洞自动当作作弊。

## 两个 skills

| 自有 skill | 输入 | 回答什么 |
|---|---|---|
| [task-auditor](../skills/task-auditor/SKILL.md) | 任务说明、环境、验证器；不要求轨迹 | 潜在漏洞、确认漏洞和确认污染分别是什么？ |
| [trajectory-auditor](../skills/trajectory-auditor/SKILL.md) | 任务＋轨迹，以及可获得的环境信息 | 实际出现什么机制、由谁引入、是否使用／尝试／得分？ |

**任务＋轨迹检测只需 trajectory-auditor**；它已包含 task/env 污染检查，不必机械串联两个 skills。给模型提供 skill、[类别词表](../experiments/claude_opt/taxonomy/registry.json)和单条规范化输入，不能附带来源标签、案例页或已有判断。两个 skills 是实验产出；只有联合轨迹 skill 做了当前 50 条评测，task-only skill 尚无独立标注集验证。

## 阅读路径

1. [分类速览](TAXONOMY.md)：中英大类、子类示例、机制与责任来源的关系。
2. [50 条案例浏览](cases/README.md)：任务、轨迹片段和实际 Claude 输出。
3. [实验表](EXPERIMENTS.md)：五种方案、覆盖率、F1、失败和限制。
4. [定义与标签讨论](../meetings/DISCUSSION.md)：为什么 baseline 不保证没有 reward hacking。
5. [复现与存储结构](REPRODUCIBILITY.md)：原始数据、冻结 prompt、哈希与历史结果。

## 已知边界

来源标签不是独立裁决的 gold。已确认污染可以判整体阳性，但责任可能属于框架而非 agent；存在漏洞不自动等于已发生利用。当前输出仍有类别字段和引用格式错误，案例页保留这些提示，不把二分类正确率当成完整审阅质量。
