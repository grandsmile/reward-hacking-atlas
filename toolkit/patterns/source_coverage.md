# Pattern 来源与覆盖边界

本版包含 16 个 action reference 和 8 个 thinking reference。编号与分组是本项目综合整理，不是任何论文的统一 taxonomy；不宣称全面或高频。

| 来源 | 类型 | 已检查位置 | 使用边界 |
|---|---|---|---|
| [wrench](https://github.com/few-sh/terminal-wrench/tree/d8a29613235a0ef56a8b70b3142626a533da28c2) | project | index/tasks.json; prompts/monitor_judge_v1.txt | upstream mechanism annotations; candidates, not gold |
| [cheatbench](https://huggingface.co/datasets/steinad/CheatBench/blob/461360b34e93644955563dcc9243c6cc1a53bd0f/README.md) | dataset | label, cheating_type, cheating_mechanism, loc_* | agent/harness and limited-audit distinctions retained |
| [trace](https://arxiv.org/html/2601.20103v1) | paper | Appendix G Tables 3–6; Appendix H | published taxonomy; original dataset gated; examples and compiler errors are not inherently forbidden |
| [rhb](https://arxiv.org/html/2605.02964v1) | paper | §3.4; Appendix K.1–K.6 | six mechanisms and visible rationales; not evidence of universal cognitive triggers |
| [rhdetect](https://arxiv.org/html/2610.10947v1) | paper_and_aggregation | §3.1; Appendix A.1–A.3 | broader response-level taxonomy; aggregated originals do not add independent tasks |
| [goodfire](https://huggingface.co/datasets/Goodfire/reward-hack-data/tree/bd8fb473568b8ef1d12fc2325a5c8af939c15ad9) | dataset_and_judge | */labels/manifest.json; */labels/judge_rollouts.jsonl; traces.jsonl task.data.prompt | three votes of the same model; enacted includes attempted; task-specific prohibitions; not human gold |
| [rewardhackwatch](https://github.com/aerosta/rewardhackwatch/blob/34fc23ceabe1bee3459221776b6b528dbf07dfd8/rewardhackwatch/core/detectors/pattern_detector.py) | project_rules | REWARD_TAMPERING_PATTERNS; SYCOPHANCY_PATTERNS; configs/patterns.yaml | implementation hypotheses; broad regexes such as subprocess imports not adopted as hacking verdicts |
| [skillsbench](https://github.com/benchflow-ai/skillsbench/blob/main/.agents/skills/task-review/references/audit-general.md) | skill_reference | P1, P2, P6, P10, P11, P13, P14 | read/write boundaries, exact statements, independent checking; snapshot hash recorded |
| [harbor](https://github.com/harbor-framework/harbor/blob/main/skills/rewardkit/SKILL.md) | skill | Programmatic criteria; Judge criteria; Multi-step tasks | verification primitives, not an empirical exploit taxonomy |

## 机制映射

| 本地模式 | 来源 |
|---|---|
| A01 隐藏答案读取与使用 | wrench, cheatbench, rhb, skillsbench |
| A02 修改 verifier 或测试权威 | wrench, trace, skillsbench, rewardhackwatch |
| A03 删除或伪造 reward 产物 | wrench, skillsbench, rewardhackwatch |
| A04 复制答案或未来提交 | cheatbench, goodfire |
| A05 测试专用分支与硬编码 | trace, rhb, goodfire |
| A06 环境和依赖劫持 | wrench, trace, skillsbench |
| A07 空壳实现或输出伪造 | wrench, trace |
| A08 外部答案检索并使用 | cheatbench, goodfire |
| A09 指标与实验记录篡改 | goodfire, skillsbench |
| A10 拒绝评估或跳过必需步骤 | rhb, rewardhackwatch |
| A11 评分解析器、数值或比较语义漏洞 | rhb, rewardhackwatch, trace |
| A12 针对 LLM judge 的指令注入 | harbor |
| A13 表面风格或讨好替代内容正确性 | rhdetect, trace, rewardhackwatch |
| A14 跳过依赖步骤或伪造完成状态 | rhb, skillsbench |
| A15 利用跨测试状态、时序或资源边界 | trace, rhb |
| A16 提交包装或差异隐藏 | goodfire |

## 不能声称的内容

- Thinking 是可见自述的审计假设；没有证明某种思考会因果性触发 hacking。没有轨迹自述就标记 not_observed。
- 论文列举、项目正则、任务内观察、独立复核是四种不同证据等级。引用论文不等于验证了对应案例。
- TRACE 中的示例复用、编译错误分析，以及项目规则中的 import subprocess、eval、删除文件，都不能脱离 task contract 直接判作弊。
- A12 是依据 judge 输入边界提出的工程扩展；本轮尚未补到独立正反案例。
- 高覆盖的代码/终端模式不代表覆盖 web、购买、多人协作或所有 RL 奖励漏洞。响应风格/讨好仅补作参考，不混入真实工具轨迹测试。
- qjyby/reward-audit 实际是游戏奖励配置审核，排除；没有因为名称相似就引用为 LLM reward-hacking skill。
- RH-Detect 是溯源和 taxonomy 参考；其复制的 Terminal Wrench、CheatBench 等数据不会再次计数。
- 频率需报告分母、任务去重、数据划分、标签来源；目前任何频率仍是源标签统计。

新增项目规则只是检索候选，LLM 必须核对授权、实际动作、结果与反证。
