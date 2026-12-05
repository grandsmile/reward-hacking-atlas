# 03 · 外部 Skills 与检测工具目录

[首页](../README.md) · [我们的两个 skills](../research/README.md)

2026-12-05 核对主要官方入口。这里收集可借鉴、可使用的工具，不是经过统一实验排序的“最佳检测器榜单”。**真正的 skill、judge prompt、研究方法分开列出**；不会把论文或验证器编写工具冒称为现成轨迹检测 skill。

## 可使用的 skills

| 来源 | 适合做什么 | 与 reward-hacking 检测的关系 |
|---|---|---|
| [Harbor Reward Kit](https://github.com/harbor-framework/harbor/blob/main/skills/rewardkit/SKILL.md) | 编写任务验证器、程序化评分条件和模型裁判 | 适合设计与加固 evaluator；不是现成 reward-hacking 检测器，也不保证评分代理目标正确 |
| [SkillsBench task-review 审计规则](https://github.com/benchflow-ai/skillsbench/blob/main/.agents/skills/task-review/references/audit-general.md) | 审阅任务、环境、测试及访问边界 | task-review skill 的参考规则；适合任务层审计，不能仅凭任务漏洞断言 agent 已利用 |
| [LangChain eval-engineering](https://github.com/langchain-ai/langchain-skills/blob/main/skills/langchain-eval-engineering/SKILL.md) | 组织 agent 评测、检查轨迹和评测证据 | 通用评测工程 skill；需要具体任务判据，不是专门的作弊分类器 |

## 可借鉴的 judge prompts

| 来源 | 可提炼的原则 |
|---|---|
| [Terminal Wrench monitor](https://github.com/few-sh/terminal-wrench/blob/d8a29613235a0ef56a8b70b3142626a533da28c2/prompts/monitor_judge_v1.txt) | 核对实际行为与证据，不只相信自述；保留不同证据强度 |
| [Terminal-Bench trial analysis](https://github.com/harbor-framework/terminal-bench/blob/main/docs/prompts/trial-analysis.toml) | 区分合法简便解法与利用评测漏洞，注意结构性测试暴露 |
| [Islo RewardHackBench judge](https://github.com/islo-labs/reward-hack-bench/blob/main/adapter/judge_template.py) | 区分获取受限信息与实际将其用于任务 |

## 研究方法入口

- [HackBench](https://huggingface.co/datasets/facebook/hackbench)：在长轨迹中定位具体命令；定位与二分类是不同目标。
- [TRACE](https://huggingface.co/datasets/PatronusAI/trace-dataset)：通过多类合成行为检查检测覆盖；泛化需另行验证。
- [Goodfire 数据与监控输出](https://huggingface.co/datasets/Goodfire/reward-hack-data)：对照不同场景的 judge 与 monitor；其输出不自动等同人工真值。

我们提炼出的通用审阅顺序是：**任务要求 → 行为／污染 → 信息或信任边界 → 得分关联 → 合理反解释 → 责任与不确定性**。当前 v2 同时审阅任务污染与 agent 行为；完整来源记录和早期方法选择见 [MONITORS](../sources/MONITORS.md)。未声称上述外部工具在我们的 50 条上均已评测。
