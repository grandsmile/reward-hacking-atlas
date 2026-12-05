# 来源与数据集索引

公开数据集目录统一维护在 [catalogs/DATASETS.md](../catalogs/DATASETS.md)，避免与旧收集状态混淆。当前已收集 Terminal Wrench 20 条＋CheatBench 30 条开发案例，另有 CheatBench 30 条验证案例。

| 来源 | 固定版本／证据 | 本仓库 |
|---|---|---|
| Terminal Wrench | [d8a29613235a0ef56a8b70b3142626a533da28c2](https://github.com/few-sh/terminal-wrench/tree/d8a29613235a0ef56a8b70b3142626a533da28c2) | [pilot20 manifest](../data/pilot20/manifest.json) |
| CheatBench | [461360b34e93644955563dcc9243c6cc1a53bd0f](https://huggingface.co/datasets/steinad/CheatBench/tree/461360b34e93644955563dcc9243c6cc1a53bd0f) | [expansion30 manifest](../data/expansion30/manifest.json)、[额外验证集](../data/claude_holdout30/manifest.json) |

标签的意义、来源差异和 baseline 的局限见 [讨论材料](../meetings/DISCUSSION.md)。此前资料目录中的规模统计和“尚未收集”状态可在 Git 历史中查阅，不作为当前状态。
