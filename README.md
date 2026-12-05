# Reward Hacking Atlas

用两个轻量 skills 检查任务／环境污染与轨迹中的 reward hacking，区分整体评测问题与 agent 的责任。

| 模块 | 内容 |
|---|---|
| **[我们的研究与产出](research/README.md)** | 两个 skills、任务与轨迹分类、50 条案例、Claude 判断与实验表 |
| **[数据集目录](datasets/README.md)** | 公开 reward-hacking 数据集、来源与标签局限 |
| **[外部 Skills 目录](skill-library/README.md)** | 可借鉴的 skills、judge prompts 和检测方法 |

从 **[50 条案例](research/cases/README.md)** 开始：每条都有任务、轨迹摘录、来源标签、Claude 判断以及原始文件。

示例：[框架注入参考答案](research/cases/n13.md) · [baseline 复制明文答案](research/cases/p12.md) · [错误实现通过验证](research/cases/n15.md)。

当前 50 条是开发案例，不是 50 个独立仓库；完整覆盖的最佳来源标签 F1 为 **89.80%**。[实验表与限制](research/EXPERIMENTS.md)。
