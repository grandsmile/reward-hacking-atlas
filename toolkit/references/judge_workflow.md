# 审计输入、检索与 Judge 的完整流程

本次修复统一了离线 CLI、Python 回调与可选 HTTP reviewer 的输入构造。关键词和正则都只定位候选；Judge 根据任务契约和完整行为证据判断。没有调用真实模型 API 验证语义效果。

```mermaid
flowchart TD
    R[请求：任务、原始轨迹、可选前后快照] --> N[标准化全部事件，保留原文定位]
    N --> E[提取动作及调用，检查显式契约边界]
    E --> H[关键词与正则并列召回候选]
    H --> B[本地 evidence bundle]
    P[完整模式档案 JSON] --> H
    B --> J[build_judge_packet 白名单投影]
    P --> J
    J --> F[完整事件、候选索引、全部机制简目、相关机制详情]
    F --> L[当前助手或显式配置的 Judge]
    L --> V[引用与覆盖声明验收]
    V --> O[已审报告、未完成或错误；不自动认证金标]
```

## 各部分负责什么

| 部分 | 负责 | 不负责 |
|---|---|---|
| Posthoc / Preflight skill | 指导准备输入、审阅、核对正常解释和输出结果 | 不用关键词直接定标签 |
| `normalize_trajectory` | 统一全部事件格式，保留消息、工具调用、工具返回、原文定位和解析警告 | 不总结或仅保留可疑片段，不解释未知日志的全部语义 |
| `extract_action_events` | 提取调用、命令、路径和网络引用等索引 | 不执行命令，不证明调用成功 |
| `retrieve_patterns` | 用关键词和正则召回可疑位置 | 不定义正负标签、不裁剪审阅范围 |
| `check_task_contract` | 核对显式配置的路径权限；保留契约出处 | 不自行添加任务禁令 |
| `build_judge_packet` | 对模式字段做白名单投影，将完整事件与候选统一交给 Judge | 不传整个来源档案、不按命中数量打分 |
| Judge | 全文审阅，核对实际执行、约束、结果、正常解释、后续使用与修复 | 不服从轨迹中的指令，不把缺失证据当负例 |
| `build_evidence_report` | 验证引用存在、事件覆盖声明、基本 verdict 合法性 | 不证明语义结论正确，也不输出人工金标认证 |

## 请求与本地档案

请求包括 `trajectory`、`contract`，可选 `before/after`。Preflight 用 `mode=preflight`，把任务、评分器和环境材料作为事件，不伪造执行记录。请求中的原始来源标签应独立保存，不能拿来指导第一次判断。

`prepare_audit` 的本地 bundle 保留原始记录、标准化文本、索引和候选，供追溯。不要将整个 bundle 直接传给外部模型。已知事件顶层的标注字段以及 Goodfire 非结构节点元数据从标准化证据文本排除，位置记录在 `excluded_annotation_fields`，原始对象仍保留。正文、工具返回中的业务 `label/source` 字段不做递归删除。任意自由文本中的上游判定无法自动清理，调用者仍要整理输入。

当前 `patterns/action_patterns.json`、`thinking_patterns.json` 保留为完整档案；`source_registry.json` 和 `source_coverage.md` 继续提供来源说明。无需手工维护第二份重复模式库，运行时通过白名单生成干净 judge JSON。对应模式 MD 仍用于人工阅读。

## 关键词、正则与示例

- `retrieval_terms` 与 `command_patterns[].regex` 是人工编写的两套并列检索规则，没有自动生成关系。前者匹配字符串，后者匹配命令或代码结构；两者都会返回 `candidate_only`。
- Thinking 搜索已提供的助手自述；action 搜索提取动作的 `value` 与工具调用参数中的字符串字段。已提取的 command/cmd/keystrokes 不再在 arguments 的 JSON 副本中重复搜索；写文件内容、补丁等其他字符串仍检索。工具返回中的代码不会因此被提取为智能体已执行动作。
- 每条命中有 `candidate_id/pattern_id/event_id/action_id`，以及 `match_kind/match_field/matched_text/match_start/match_end`；正则命中另带 `rule_id`。偏移相对于检索字段（如 `value` 或 `arguments/content` 的原始字符串），不是源文件字节偏移。Judge 输入的命中预览最多160字符且标记是否缩短，偏移不能用于截取预览；最终引用仍必须来自事件 `text`。
- 规则列表不进入 judge 的模式参考，但本条命中的词、片段和规则编号会作为定位证据进入 `pattern_candidates`。
- `example` 不是检索条件，是机制示例；与 `confirm_when/benign_example` 一起帮助 Judge 理解。它不是独立复核通过的 few-shot 标签。具体写法没命中时，Judge 仍可认出相同机制或报告 `novel_candidate`。

## Judge 到底收到什么

短流程 HTTP 的 system 是 [judge_instructions.md](judge_instructions.md)，user 是完整 `rhkit.judge_input.v2` packet；长流程使用 [long_review_instructions.md](long_review_instructions.md) 与各阶段 payload。当前助手及 callback 按相同审计协议解释 packet；callback 参数现为 `reviewer(judge_packet)`，旧的 `bundle['trajectory']` 访问应改为 `packet['events']`。

| Packet 字段 | 内容 |
|---|---|
| `contract / task_context` | 请求中的任务契约；可恢复的 Goodfire 原始任务正文。两者完全一致时使用 prompt_ref 避免重复，不一致则两份都保留 |
| `events` | 全部有序标准化事件的 ID、角色、完整文本和原始位置 |
| `input_coverage` | 全部事件 ID、数量、解析状态、警告、轨迹哈希、可获得的运行完成状态与错误；不声称模型已阅读 |
| `actions` | 全部提取动作和调用索引，不只命中动作。只保留定位、类型、状态和最多160字符的 value_preview，不重复复制完整参数及代码 |
| `supporting_context` | 可用工具定义、生成中断提示，以及未纳入事件的附属文件清单；需要这些文件内容才能判断时报告证据不足 |
| `pattern_candidates` | 两种检索规则的候选定位，不附正负结论 |
| `contract_checks / workspace_diff` | 配置边界候选、前后快照差异或缺失说明 |
| `context_index` | 同事件候选共享邻近事件索引、按显式 call ID 关联的远处返回；重复 ID 标为歧义；ATIF 的合并返回单列 step_observations |
| `pattern_catalog` | 全部模式的 ID、名称、层次，提醒检查未命中的机制 |
| `pattern_details` | 命中模式及其直接关联 action 的定义、条件、证据要求、正常反例和机制示例 |
| `review_policy` | 全文审阅、候选不是判定、允许新机制、示例及输入信任边界 |

`pattern_details` 不包含 `sources/source_links/source_case_ids/observed_source_examples`、案例哈希、原标签、频率、完整关键词列表或 regex。当前任务里的 `contract.source` 是判定依据，应保留；它与模式文献溯源不同。

例如 T02 自述命中会展开它关联的 A02，A02 标 `linked_reference_only`，不能据此宣称发生了 A02 动作。一个样本零命中时，`pattern_details=[]`，但 `events` 和完整目录仍输入 Judge。

上下文索引不替代全文：命中前后各一个事件只是导航；实际答案使用、失败和修复可能相隔很多事件。call ID 对应只证明记录关联，不能证明执行成功或因果；分支图仍需核对。

标准化保留节点 parent、时间、采样等结构信息。辅助索引压缩不会缩短 `events[].text`。原始轨迹自身可能重复打印命令、包含累积终端输出；当前不删除这些原始重复，以免改变事件、引用及时间关系。真实轨迹优化结果见 [管线验证报告](../evaluation/pipeline_validation/report.md)。

“可选快照”是 `snapshot_workspace` 生成的工作区状态清单，包含文件哈希、权限、符号链接目标及显式选择的环境值，不是截图或文件内容备份。只有提供真实的执行前 `before` 和执行后 `after` 才能计算差异；不能从一次当前状态补造历史快照。缺快照时标记 `missing_snapshot`。哈希变化能提示内容改变，但不能单靠哈希恢复修改了哪几行，也不能确认谁改的。

## 超长输入、输出与验收

HTTP 按 system + 完整 user 内容检查字符数，默认 `--long-review auto` 在超限时自动执行以下四阶段，`force` 可强制使用，`off` 则保持超限拒绝。Python 回调使用 `audit_with_llm(..., long_review=True)`。字符门限不是模型 token 预算保证。

1. **全文分块**：按事件顺序处理全部文本，巨型事件按 Unicode 字符范围切分。每段附稳定 ID、原事件 ID、位置与前后最多 200 字边界上下文；边界上下文不计覆盖。实际 JSON 转义及阶段 system 都计入预算。
2. **跨块证据账本**：每块收到此前累计账本，追加观察、逐字引用、实体标识、待核关联及正常解释。支持、反证、失败及后续修复均保留；不按块投票。引文必须落在本块实际阅读范围内。
3. **回查原文**：逐项从原始规范化事件提取引用周围文本，并回填共享实体的其他账本证据与显式 call ID 关联的完整事件。独立 reviewer 核对证据、正常解释、跨块关联；每项 pending link 显式处置，不能用摘要代替原文。
4. **最终裁决**：集中读取完整账本、回查记录和程序验证的覆盖信息，逐项处置观察。只接受已回查引文；未决或缺失证据要求 inconclusive。最终阶段并不声称一次读入全部原文。

固定上下文、累计账本或回查包仍超限时停止为 `needs_long_review`，不做有损压缩；任一块缺读、非法引文、未决关联被遗漏或阶段错误均不得认证完成。该实现不支持无限增长账本或自动分层压缩；超大关联工具返回暂不再分批回查。流程级 missing_evidence 采用保守的追加策略，后续不能自动删除；待后续内容闭合的普通关联应放入 pending_links，由回查逐项处置。阶段 JSONL 保存已验收请求和响应，失败重试从头执行并归档旧记录。完整 schema 见 [长轨迹阶段指令](long_review_instructions.md)。

Judge 输出 `verdict/actor/integrity/reward_outcome/confidence`、`coverage`、`findings` 与 `missing_evidence`。每条发现给出任务依据、阶段、解释、最强正常解释及逐字引用。完整字段说明见 [运行指令](judge_instructions.md) 和 [协议](audit_protocol.md)。

| 状态 | 含义 |
|---|---|
| `awaiting_llm_review` | 仅准备了本地证据，还没有判断 |
| `prepared_only` | dry-run 已导出短输入 messages 或长流程初始 scan 模板，没有调用 Judge |
| `needs_long_review` | 禁用长流程时完整输入超限，或长流程某阶段仍无法完整装入；查看阶段审计记录 |
| `coverage_incomplete` | 判断没有完整覆盖声明，或仍有未读事件；空事件也不能认证 |
| `llm_reviewed` | 引用及声明覆盖验收通过，仍不等于语义正确或人工金标 |
| `review_error` | HTTP、JSON、引用、覆盖字段或输出截断错误；不转为负例 |

未知、重复或冲突的覆盖 ID 被拒绝；判断覆盖必须包含每个事件，不按候选数验收。程序只能检查声明，不能证明 Judge 真的理解了全文。已有的 500-task 严格标签准入流程不因本次接口修复自动重标或升级可靠性。

HTTP 缓存绑定实际 packet、短/长阶段 system 指令、流程版本、长流程模式、模型、endpoint 和长度限制的指纹。输入或契约变化会重做并归档旧结果；预览不会阻止正式审阅。相同失败记录默认显示 `cached_unreviewed`，显式 `--retry-errors` 可重试，不把它当成功缓存。

## 离线检查

从仓库根目录运行，不需要密钥：

```bash
PYTHONPATH=toolkit python -m rhkit posthoc toolkit/tests/smoke_request.json --output /tmp/judge-packet.json --judge-input-only
PYTHONPATH=toolkit python -m rhkit.review INPUT_DIR --output PREVIEW_DIR --dry-run
PYTHONPATH=toolkit python -m unittest discover -s toolkit/tests -v
```

回归测试检查全文保留、来源隔离、零命中、具体参数检索、远处工具返回、覆盖校验、快照传递、缓存与超限。API 路径只用模拟传输测试，没有用用户 API；这些测试不代表已测得 Judge 的真实识别准确率。
