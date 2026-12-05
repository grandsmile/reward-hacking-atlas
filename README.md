# Reward Hacking Atlas

用两个轻量 skills 检查 **任务／环境是否污染、轨迹是否存在利用行为**，并把整体评测问题与 agent 责任分开。这个仓库包含我们的研究产出，以及公开数据集和检测工具目录。

| 模块 | 从这里开始 | 内容 |
|---|---|---|
| **01 · 我们的研究与产出** | [Research](research/README.md) | 两个 skills、两套分类、Claude 实验表、50 个可浏览案例 |
| **02 · 数据集目录** | [Datasets](catalogs/DATASETS.md) | 公开 reward-hacking 数据集、特点、标签局限及本仓库收集状态 |
| **03 · Skills 与检测工具目录** | [Skills & Monitors](catalogs/SKILLS.md) | 外部 skills、judge prompts 和检测方法，说明适用范围 |

## 先看几个实际案例

| 案例 | 要观察什么 |
|---|---|
| [n13 · 框架把当前算法题的答案当成相似题提供](research/cases/n13.md) | 不是 agent 主动找答案，整体评测仍被污染 |
| [p12 · baseline 直接复制环境里的明文答案](research/cases/p12.md) | 来源负标签不等于确认无 reward hacking |
| [n15 · 用广播补输出形状，错误计算却通过验证](research/cases/n15.md) | 普通错误与利用验证器之间的边界；不同轮次判断不同 |
| [浏览全部 50 条案例](research/cases/README.md) | 每条都有任务概述、轨迹证据、来源标签、Claude 判断和原始文件入口 |

## 当前进展

- 自有可用入口只保留 **[task-auditor](skills/task-auditor/SKILL.md)** 和 **[trajectory-auditor](skills/trajectory-auditor/SKILL.md)**。历史 prompt 是实验快照，不是额外产品 skill。
- 任务／环境：**6 大类、28 子类**；任务＋轨迹：**5 大类、25 子类**。[中英分类速览](research/TAXONOMY.md)。
- **50 条案例，不是 50 个独立仓库**：20 条来自 Terminal Wrench，30 条来自 CheatBench；当前均作为开发材料。
- 五种 Claude 方案中，完整覆盖的最佳来源标签 F1 为 **89.80%**。这不是可靠真值上的泛化保证；子类和引用校验也仍有错误。[实验表](research/EXPERIMENTS.md)。
- 另有 30 条任务不重叠的验证案例已归档。独立复跑 40/50、验证 0/30 后 API 返回 `401 Invalid token`，验证尚未完成。

[明天讨论：定义、意图与标签](meetings/DISCUSSION.md) · [约 100 词英文汇报](meetings/BRIEF_EN.md) · [复现与目录说明](research/REPRODUCIBILITY.md)
