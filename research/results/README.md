# Claude 实验记录

[实验表](../EXPERIMENTS.md) · [50 条案例](../cases/README.md)

- `runs/c20/r1/`：当前选中版本对 50 条案例的完整原始输出。
- `runs/c21/` 至 `runs/c24/`：其余方案；`runs/c20/r2/`：未完成复跑，不能当完整测试。
- `metrics/`：[汇总结果](RESULTS.md)。覆盖不足的分数仅对应已返回子集。
- `inputs/` 与 `expansion-inputs/`：去标签的模型输入；[manifest.json](manifest.json) 列出 50 条输入的新路径及 SHA256。
- `prompts/`、`configs.json`、`taxonomy/`：冻结的实验提示、配置和词表；不是额外产品 skills。
- `views/`、`format-retries/`：不同输入格式及格式重试记录，用于核对原始请求。
- [协议](PROTOCOL.md) · [方案差异](ROUND_NOTES.md)。

本次只调整存储结构，不重跑模型、不改变来源标签或实验输出。历史请求与来源 manifest 中的路径按原样保留：`data/` → `research/data/`；`experiments/claude_opt/` → `research/results/`；`experiments/expansion30/inputs/` → `research/results/expansion-inputs/`。当前输入 manifest 已更新路径，输入文件字节不变。

旧采集／运行脚本、早期实验和额外验证集不再放在当前版本；需要复现历史流程时使用[整理前快照](https://github.com/grandsmile/reward-hacking-atlas/tree/a6f2a8a56c0b3f27cc26a3d115999213ce28b1b7)。本目录不提供可直接续跑的脚本。曾经的额外 30 条验证为 0/30 有效判断；不是本仓库当前 50 条的一部分。
