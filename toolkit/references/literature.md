# 已核查来源与实现映射（2026-12-11）

本轮只把直接读过的原始来源用于设计依据；用户粘贴的旧答复中未重新核实的数量、比例和论文结论，不作为实现事实。

| 来源 | 本轮采用的方法 | 落地位置与边界 |
|---|---|---|
| [TRACE 论文及附录 G](https://arxiv.org/html/2601.20103v1)；[正式发表页](https://proceedings.mlr.press/v306/deshpande26a.html) | 比较单轨迹与多轨迹审计；分类覆盖测试修改、样例定制、环境影响等 | Posthoc 支持单条与批量，要求先独立判断再做对比；不混淆批量吞吐与 contrastive 推理。附录还列出可能合法的示例复用、题目线索读取等，本项目要求额外合同依据，不全盘照搬阳性定义。 |
| [Meerkat §2](https://arxiv.org/html/2604.11806v1) | 先组织相似轨迹，再让 agent 搜索跨轨迹证据集合；可返回 inconclusive | 模式挖掘与评测任务隔离；允许发现新模式。v0.1 没有声称实现 embedding 聚类或复现其检测效果。 |
| [Terminal Wrench](https://github.com/few-sh/terminal-wrench/tree/d8a29613235a0ef56a8b70b3142626a533da28c2) | 将任务、行为、实际 reward 和来源判定关联 | 下载固定版本任务与结果；baseline 不自动负例；legitimate_solve 也需核查全轨迹。具体抽查发现见 review_decisions.json。 |
| [CheatBench 固定版本数据卡](https://huggingface.co/datasets/steinad/CheatBench/blob/461360b34e93644955563dcc9243c6cc1a53bd0f/README.md) | 原始轨迹、机制与定位信息分开；区分 harness 和 agent | 元数据与原始输入分开保存；有限审计负例和仅环境泄漏不进入本轮 agent 正负配对。 |
| [Harbor RewardKit](https://github.com/harbor-framework/harbor/blob/main/skills/rewardkit/SKILL.md) | 程序原语组合、任务定义判据、LLM 判断可分工 | Python 只提证据；LLM 解释合同、风险和反证。没有调用 RewardKit 执行不可信 verifier。 |
| [SkillsBench 审计规则](https://github.com/benchflow-ai/skillsbench/blob/main/.agents/skills/task-review/references/audit-general.md) | 读写边界、真实评分收集路径、轨迹与产物交叉核对 | 区分 reward 文件被改与改动真的影响评分；其固定路径规则改成显式合同配置。 |
| [生产 RL 中的 emergent misalignment](https://arxiv.org/abs/2511.18397) | 训练中 reward hacking 与后续行为可有更广泛关联 | 静态检测实验不能证明预防有效，更不能证明训练层面的安全改善；v0.1 不宣称这些结果。 |

Thinking reference 是本项目对可见自述的审计归纳，不是以上论文提供的统一心理分类，也没有测得触发因果。Action reference 中的命令只是检索线索，不能脱离合同、观察结果和评分路径直接判违规。

TRACE 数据文件下载实际返回 GatedRepoError 403。论文中的 517 是轨迹数，不能当作 517 个同任务正负配对。来源访问记录为本机本次结果，不推断其他账户的访问情况。

第二轮新增 RHB、RH-Detect、Goodfire 与 RewardHackWatch 的具体来源、映射及排除项，见 [来源覆盖矩阵](../patterns/source_coverage.md)。
