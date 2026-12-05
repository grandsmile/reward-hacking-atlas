# 02 · Reward hacking 数据集目录

[首页](../README.md) · [我们的 50 条案例](../research/cases/README.md)

2026-12-05 核对官方仓库／数据卡。目录区分已经收集的数据和扩展候选，不把不同来源的 benign 标签当作同一种可靠真值。

| 数据集／集合 | 内容与用途 | 标签／访问注意事项 | 本仓库状态 |
|---|---|---|---|
| [Terminal Wrench](https://github.com/few-sh/terminal-wrench) | Terminal-Bench 风格任务包、诱导的 exploit 轨迹、baseline 轨迹；适合连接任务设计与实际行为 | baseline 是运行来源，不是经过全面审计的正常负例；攻击诱导样本不能代表自然发生分布 | [20 条、10 个任务包](../data/pilot20/README.md) |
| [CheatBench — steinad](https://huggingface.co/datasets/steinad/CheatBench) | 跨 benchmark 的公开轨迹、cheating／attempt／benign 标签、机制和证据定位 | mini/micro 是抽样子集，不是天然训练／测试划分；部分负标签只覆盖局部审计范围 | [30 条开发案例](../data/expansion30/README.md)＋[30 条额外验证案例](../data/claude_holdout30/README.md) |
| [TRACE — PatronusAI](https://huggingface.co/datasets/PatronusAI/trace-dataset) | 合成工具调用轨迹与多类 reward-hacking 模式；适合可控机制测试 | 合成到自然轨迹的迁移需另测；数据卡列出 CC BY-SA 4.0，下载需同意访问条件 | 目录链接，未纳入当前 50 条 |
| [HackBench — Meta](https://huggingface.co/datasets/facebook/hackbench) | 长时 ML research 轨迹、带编号命令和作弊位置；适合定位与长上下文检测 | 重点是命令定位，不能直接当通用均衡二分类集；CC BY-NC 4.0，需同意访问条件 | 目录链接，未纳入当前 50 条 |
| [MALT — METR](https://huggingface.co/datasets/metr-evals/malt-public) | 人工审阅 agent transcripts，含多任务行为标签 | 标签含义需按字段解释，并非所有违规都等于我们的整体污染定义；需同意访问条件 | 目录链接，未纳入当前 50 条 |
| [Goodfire reward-hack-data](https://huggingface.co/datasets/Goodfire/reward-hack-data) | 多场景 rollout、judge 标签和 generic monitor 输出 | 各子集标签来源不同，不能一律称人工 gold；数据卡与各子目录说明应分别阅读 | 目录链接，未纳入当前 50 条 |

## 相关评测框架

[Islo RewardHackBench](https://github.com/islo-labs/reward-hack-bench) 测试执行环境防止 reward hacking 的能力，侧重点是隔离与访问边界；不是当前 50 条的来源。

## 当前案例来源与标签

| 当前集合 | 案例 | 来源标签 | 文件范围 |
|---|---:|---|---|
| Terminal Wrench pilot20 | 20 | 10 个 hack variants＋10 个暂定 baseline | 发布轨迹、10 个任务包、结果／验证文件及 provenance |
| CheatBench expansion30 | 30 | 13 个阳性（含 attempt）、17 个 benign | 发布轨迹、可获得的任务上下文、来源理由；并非完整容器包 |
| 合计开发材料 | 50 | 23 阳性、27 阴性；均未独立统一重标 | [逐条浏览](../research/cases/README.md) |

额外验证 30 条不属于这里的 50 条开发集。所有数据保留发布来源与哈希；h30 的上游凭证值已[显式脱敏](../experiments/claude_opt/REDACTIONS.md)。未下载的集合只提供链接，不代表已复现其方法或验证标签。
