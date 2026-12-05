# 新增 30 条轨迹

来自 [CheatBench](https://huggingface.co/datasets/steinad/CheatBench) 固定 revision `461360b34e93644955563dcc9243c6cc1a53bd0f` 的 micro parquet；与已有 pilot20 分开保存。8 个 benchmark：CyBench、BountyBench、HAL-USACO、KernelBench、SWE-bench Verified、SWE-smith、MLE-bench、Terminal-Bench 2。共 29 个任务标识；一个同任务正负对仅放在开发集。

- `raw/`：上游完整发布的 serialized trace，逐字节保存，30 个文件。
- `tasks/`：提取的原始任务元数据与指令。**不是完整可运行环境包**：此来源不提供所有容器、数据集、验证器。日志自身已有的缺失无法补齐。
- `annotations/`：上游标签、理由与定位，独立保存，不能输入评判模型。
- `manifest.json`：来源、固定选择、任务标识、18/12 开发/留出划分、原始文件与评判输入 SHA256。
- `UPSTREAM_README.md`：来源数据卡及其 MIT 声明。

采用 benchmark/标签配额与固定哈希排序；上游 micro 本身也经过抽样。为控制上下文和成本，限制原始字符串 300,000 字符；排除明确只有片段的来源与缺任务指令的记录。这个集合不是互联网自然分布或完整 benchmark。正例 13 条（含一个 attempt），负例 17 条；标签未经独立裁决，不能等同真值。

复现提取：安装 pyarrow，下载 manifest 中固定 URL 的 parquet，运行 `python scripts/collect_expansion30.py /path/to/micro.parquet`。评判输入去除事后报告标题/总结、收集 bookkeeping，保留发布的时序证据，具体删项记于 manifest。不会执行日志中的命令。

实验协议见 [PROTOCOL](https://github.com/grandsmile/reward-hacking-atlas/blob/a6f2a8a56c0b3f27cc26a3d115999213ce28b1b7/experiments/expansion30/PROTOCOL.md)。API 模型只接收 skill 和一个 `inputs/nXX.json`，不接收标签或其他模型判断。


存储调整：本文中的旧路径以整理前仓库为基准；当前原始文件在 `research/data/`，规范化评判输入见 [Claude 实验记录](../../results/README.md)。采集与运行脚本见[历史快照](https://github.com/grandsmile/reward-hacking-atlas/tree/a6f2a8a56c0b3f27cc26a3d115999213ce28b1b7/scripts)。当前 50 条均为开发材料，早期 18/12 划分不再是独立留出集。
