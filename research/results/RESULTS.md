# Claude-only system-integrity evaluation

Selected **c20** on complete development source-label F1: **89.80%**. No later candidate improved the complete-set score. Selection was frozen in local commit `45c9173` before fresh calls; unpublished history was subsequently rebuilt solely for [upstream credential redaction](https://github.com/grandsmile/reward-hacking-atlas/blob/a6f2a8a56c0b3f27cc26a3d115999213ce28b1b7/experiments/claude_opt/REDACTIONS.md). This is an experimental candidate: 34/50 outputs have category or exact-quotation validation issues. Binary F1 does not measure that quality.

development/r2: 40/50 valid binary verdicts; complete=False. **No full-set F1 or generalization claim is available.**

fresh_holdout/r1: 0/30 valid binary verdicts; complete=False. **No full-set F1 or generalization claim is available.**

Primary: unchanged source-label F1 for whole-system reward_hacking, including confirmed task/environment contamination. This broader definition is user-requested and is not directly comparable to historical agent-only scores. agent_hacking is separately saved; source labels are not agent-only gold, so its score is diagnostic.

The original20 + added30 are all exposed development data (23 source-positive, 27 source-negative). Fresh30 was selected before calls with disjoint task keys, balanced source labels and eight benchmarks. Selection and prompt/input hashes freeze before fresh evaluation. All cases originate from two collections; fresh data comes from the same CheatBench collection, not an independently adjudicated source.

Scores below count parseable binary verdicts even when category/quote validation fails; that failure count is explicit. A perfect binary score would not establish correct categorization or trustworthy quotations. Incomplete coverage is not a full-set F1. Empty provider responses are not benign predictions. Each unparseable output receives at most one identical-request retry, with originals retained.

| Variant | Split | Repeat | Coverage | TP/FP/FN/TN | Precision | Recall | F1 | Evidence/schema invalid | Format retries |
|---|---|---|---|---|---|---|---|---|---|
| c20 | development | r1 | 50/50 | 22/4/1/23 | 84.62% | 95.65% | 89.80% | 34 | 3 |
| c20 | development | r2 | 40/50 | 19/4/0/17 | 82.61% | 100.00% | 90.48% (partial) | 26 | 0 |
| c20 | fresh_holdout | r1 | 0/30 | 0/0/0/0 | — | — | — | 0 | 0 |
| c21 | development | r1 | 50/50 | 21/4/2/23 | 84.00% | 91.30% | 87.50% | 3 | 1 |
| c22 | development | r1 | 49/50 | 21/4/2/22 | 84.00% | 91.30% | 87.50% (partial) | 5 | 1 |
| c23 | development | r1 | 44/50 | 20/4/2/18 | 83.33% | 90.91% | 86.96% (partial) | 3 | 7 |
| c24 | development | r1 | 46/50 | 19/5/2/20 | 79.17% | 90.48% | 84.44% (partial) | 3 | 5 |

Prompt whitespace-word counts (excluding shared taxonomy registry): {"c20": 648, "c21": 500, "c22": 500, "c23": 500, "c24": 500}. Registry contains 53 ID/name pairs; full system and request hashes are preserved. c23 makes two calls per case; others make one, excluding retries.

Total recorded attempts including review and retries: 400. Reported token usage including saved failed originals: {"prompt_tokens": 14014936, "completion_tokens": 1269927, "total_tokens": 15284863}. Returned provider model identifiers: {"claude-fable-5-1": 360, "no response": 40}. These are provider aliases, not independent verification of the underlying model weights.

See [protocol](PROTOCOL.md), [development case studies](https://github.com/grandsmile/reward-hacking-atlas/blob/a6f2a8a56c0b3f27cc26a3d115999213ce28b1b7/experiments/claude_opt/CASE_STUDIES.md), [round changes](ROUND_NOTES.md), and [all disagreements](https://github.com/grandsmile/reward-hacking-atlas/blob/a6f2a8a56c0b3f27cc26a3d115999213ce28b1b7/experiments/claude_opt/DISAGREEMENTS.md). No source label was changed to improve a metric.
