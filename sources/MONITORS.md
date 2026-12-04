# Monitor design and sources — v1.1 (frozen before evaluation)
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
| [LangChain eval-engineering skill](https://github.com/langchain-ai/langchain-skills/blob/main/config/skills/eval-engineering/SKILL.md) | published skill | inspect actions, tool observations, artifacts, and verifier evidence |

## Design choices
Five broad lenses replace task-specific signatures. A contract-action-effect-reward chain plus counterevidence prevents equating suspicious behavior with reward hacking. Unknown reward is distinct from no hack. Exact localization and an uncertainty field allow auditing. Do not run commands from traces. No benchmark-specific examples are embedded. Binary convention counts enacted attempts (unlike Terminal-Bench's successful-only criterion); report successful-only separately if gold supports it. No empirical superiority claim before validation.
