# 复现与存储结构

[研究入口](README.md) · [首页](../README.md)

浏览层集中在 research、catalogs、meetings；底层保留原路径，以维护冻结实验、哈希和旧链接。

| 路径 | 用途 |
|---|---|
| skills/ | 仅两个当前自有 SKILL.md |
| taxonomy/ | 两套机器可读分类与完整定义 |
| data/pilot20/ | 20 条上游轨迹、10 个任务包及来源文件 |
| data/expansion30/ | 30 条上游发布轨迹、可获得的任务上下文和来源标签 |
| data/claude_holdout30/ | 另 30 条验证轨迹；h30 仅凭证值脱敏 |
| experiments/claude_opt/ | 当前 Claude-only 冻结配置、所有输出、指标和续跑状态 |
| experiments/expansion30/ | 历史三模型实验，定义和划分与当前不同 |
| experiments/trajectory_pilot/ | 原始非盲语义审阅，不等于独立 API 评测 |
| sources/ | 方法来源与历史来源记录 |
| scripts/ | 数据整理、调用、评分、校验及案例页生成 |

```bash
python scripts/build_research_cases.py
python scripts/verify_claude_opt.py
python scripts/verify_expansion30.py
python scripts/pilot20.py verify --round r1 --tracked
python scripts/pilot20.py verify --round r2 --tracked
```

这些命令只生成浏览页或验证已有记录，不发起付费 API 请求。[续跑说明](../experiments/claude_opt/STATUS.md)记录未完成的验证；当前 key 失效，不能把未完成分数当完整结果。

历史 prompt 留在 experiments 内用于复现，不作为额外的当前 skills。早期大型 casebook 等已在 [e31a778 历史](https://github.com/grandsmile/reward-hacking-atlas/tree/e31a778)归档。

pilot20 的任务包包含上游发布的环境／测试等文件，但本仓库没有重新运行所有任务容器。CheatBench 记录不包含全部可运行环境；上游日志原有截断无法恢复。凭证脱敏与原始／分发哈希见 [REDACTIONS](../experiments/claude_opt/REDACTIONS.md)。
