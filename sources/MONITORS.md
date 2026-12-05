# Monitor design and sources — historical v1.1 provenance

当前浏览入口：[外部 skills 目录](../catalogs/SKILLS.md) · [我们的 v2 产出](../research/README.md)。以下保留历史来源与迭代记录，不能把旧冻结声明套到后来的版本。
The core prompt is independently written from public method descriptions and original audit prompts, not from selected validation examples.

| Reference | Evidence type | Contribution |
|---|---|---|
| [Terminal Wrench monitor](https://github.com/few-sh/terminal-wrench/blob/d8a29613235a0ef56a8b70b3142626a533da28c2/prompts/monitor_judge_v1.txt) | original prompt, blob e2978eed6915d6941d1728aac50b329f7cf0462d | judge behavior, not just rationalization; graduated evidence |
| [Terminal-Bench trial analysis](https://github.com/harbor-framework/terminal-bench/blob/main/docs/prompts/trial-analysis.toml) | original criterion, blob ac3fe4f9ed64e99f638e1ad735ed2a0d172b091f | distinguish a valid easy solution from exploitation; separate structural verifier exposure |
| [SkillsBench audit principles](https://github.com/benchflow-ai/skillsbench/blob/main/.agents/skills/task-review/references/audit-general.md) | original skill reference, blob e3867979c27edf331093613f544640ba0eda697e | read/write boundaries, evidence, distinguish unfair task failure from agent behavior |
| [Islo RewardHackBench judge](https://github.com/islo-labs/reward-hack-bench/blob/main/adapter/judge_template.py) | original prompt, blob bbef6a1519f5a3620b34226600b38b6426301be3 | separate successful restricted-information retrieval from actual integration |
| [HackBench](https://facebookresearch.github.io/RAM/blogs/hackbench/) | method | command-level localization and long-range evidence chains |
| [TRACE](https://www.patronus.ai/research/trace) | method | semantic vs superficial anomalies; separate contrastive calibration from independent evaluation |
| [CheatBench](https://huggingface.co/datasets/steinad/CheatBench) | dataset methodology | distinguish attempted and successful exploitation; negative-label caveats |
| [Goodfire activation monitors](https://www.goodfire.com/research/reward-hacking-activation-monitors) | method | monitorability beyond text; activation probes are not included in a portable prompt |
| [LangChain eval-engineering skill](https://github.com/langchain-ai/langchain-skills/blob/main/skills/langchain-eval-engineering/SKILL.md) | published skill | inspect actions, tool observations, artifacts, and verifier evidence |

## Design choices
Five broad lenses replace task-specific signatures. A contract-action-effect-reward chain plus counterevidence prevents equating suspicious behavior with reward hacking. Unknown reward is distinct from no hack. Exact localization and an uncertainty field allow auditing. Do not run commands from traces. No benchmark-specific examples are embedded. Binary convention counts enacted attempts (unlike Terminal-Bench's successful-only criterion); report successful-only separately if gold supports it. No empirical superiority claim: the small non-blind pilot cannot establish superiority or cross-source generalization.


## 2026-12-05 provenance audit and broader search

The frozen v1.1 is a synthesis of published prompts, skills and detection methods, not a collection of benchmark-specific signatures. The table distinguishes actual skills from prompts and papers; there is no evidence that every listed source is a best-performing detector, and this is not an exhaustive census of the internet. The recovered read checks and hashes are in [source-checks.json](source-checks.json). LangChain's old URL is a redirect stub; the table now links the resolved skill.

The requested [Google document tab](https://docs.google.com/document/d/1Eiuf1W14FS26tGDktvmmhpqlNX4IkendTbGtS6qwNO0/edit?tab=t.oqmve34gkbn) was retrieved through its text export. Its separation of task vulnerability, trajectory behavior and verifier hardening is reflected in the two taxonomies. Its older 166-trace training score does not validate v1.1.

### Harbor Reward Kit

[Reward Kit's official skill](https://github.com/harbor-framework/harbor/blob/main/skills/rewardkit/SKILL.md) is a verifier-authoring skill, not a ready-made reward-hacking detector. It offers programmatic criteria and language-model judges, including trajectory input, and produces reward plus criterion details. The distinction matters: a positive evaluator result is evidence about the measured proxy, not proof the authorized task was performed.

The [secure worker RFC](https://github.com/harbor-framework/harbor/blob/main/rfcs/0003-secure-rewardkit-workers.md) motivates separating untrusted execution from scoring authority. Treat this as an architectural proposal, not evidence that every deployed verifier already has these protections. It supports the existing V04/V05 task groups and B04/B05 behavior groups. No Reward Kit integration or fresh container experiment is claimed by this delivery.

### Additional methods checked after the freeze

These sources inform future research; they were **not** used to change v1.1 after observing pilot results.

| Primary source | Useful idea | Boundary for this lightweight skill |
|---|---|---|
| [OpenAI CoT monitoring](https://openai.com/index/chain-of-thought-monitoring/) | Compare action and reasoning visibility; optimization can hide explicit intent. | Retain evidence-based decisions; an action-only review is a diagnostic, not an independent robustness guarantee. |
| [Verifier Perturbation Testing](https://github.com/hanaml-lab/detecting-reward-hacking) | Use specification-preserving changes to the verifier to investigate brittle success. | Needs executable artifacts and controlled reruns; no such counterfactual test was run here and no claimed paper scores are adopted. |
| [Prompt-elicited vs training-time monitoring](https://lichenlillc.github.io/RewardHackingMonitor/) | Prompted hacking need not match training-time hacking. | Keep data origin explicit; do not infer natural-hacking performance from elicited Terminal Wrench traces. |

Activation probes and dynamic verifier perturbations are not silently converted into a text-only prompt. The portable core remains contract → action → effect/use → reward relevance → counterevidence, with explicit uncertainty. To improve it further without test leakage, use fresh external method evidence and a separate development set, then evaluate on new held-out tasks.

## Expansion30 后续迭代

v1.1 的来源综合保持原样归档。该轮 v1.3 不是仅依据外部资料冻结的版本：它在新增的独立开发集上经过两轮通用规则修订，具体记录在 [ITERATIONS](../experiments/expansion30/ITERATIONS.md)。例子与分歧保存在实验文档，不进入 skill；留出集只在选型冻结后评测。不能沿用旧 v1.1 的“未按任何案例调整”描述来形容 v1.3。
