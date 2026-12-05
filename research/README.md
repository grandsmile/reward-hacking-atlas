# 01 · 我们的研究与产出

[首页](../README.md) → 我们的研究

目标是检测已实施的利用行为和已确认的任务／环境污染，不把可疑措辞、低能力或潜在漏洞自动当作作弊。

## 两个 skills

| 自有 skill | 输入 | 回答什么 |
|---|---|---|
| [task-auditor](skills/task-auditor/SKILL.md) | 任务说明、环境、验证器；不要求轨迹 | 潜在漏洞、确认漏洞和确认污染分别是什么？ |
| [trajectory-auditor](skills/trajectory-auditor/SKILL.md) | 任务＋轨迹，以及可获得的环境信息 | 实际出现什么机制、由谁引入、是否使用／尝试／得分？ |

**任务＋轨迹检测只需 trajectory-auditor**；它已包含 task/env 污染检查，不必机械串联两个 skills。给模型提供 skill、[类别词表](results/taxonomy/registry.json)和单条规范化输入，不能附带来源标签、案例页或已有判断。两个 skills 是实验产出；只有联合轨迹 skill 做了当前 50 条评测，task-only skill 尚无独立标注集验证。

## 内容导航

| 内容 | 入口 |
|---|---|
| 分类 | [中英速览](TAXONOMY.md) · [完整分类定义](taxonomy/README.md) |
| 50 条案例 | [逐条浏览任务、轨迹与判断](cases/README.md) |
| Claude 实验 | [实验表](EXPERIMENTS.md) · [原始输入与输出](results/README.md) |
| 原始材料 | [20 条 Terminal Wrench](data/pilot20/README.md) · [30 条 CheatBench](data/expansion30/README.md) |

来源标签未经独立统一裁决。只有 trajectory-auditor 做了当前 50 条评测，task-only skill 尚无独立标注集验证。当前输出仍有类别字段和引用格式错误，案例页保留这些提示。
