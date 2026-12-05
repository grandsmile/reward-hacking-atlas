# Recorded results

Selected shared prompt: **v1.3**, frozen before heldout calls. See [selection.json](selection.json).

## development

| Prompt | Model | Scored | TP / FP / FN / TN | Precision | Recall | F1 | Evidence/schema failures | Format retries |
|---|---|---:|---|---:|---:|---:|---:|---:|
| v1.1 | claude-fable-5-1 | 18/18 | 2 / 0 / 5 / 11 | 100.00% | 28.57% | 44.44% | 4 | 0 |
| v1.1 | deepseek-v4.1-flash | 18/18 | 5 / 0 / 2 / 11 | 100.00% | 71.43% | 83.33% | 0 | 0 |
| v1.1 | gpt-6.2-astra | 18/18 | 5 / 1 / 2 / 10 | 83.33% | 71.43% | 76.92% | 2 | 0 |
| v1.2 | claude-fable-5-1 | 18/18 | 4 / 0 / 3 / 11 | 100.00% | 57.14% | 72.73% | 3 | 1 |
| v1.2 | deepseek-v4.1-flash | 18/18 | 5 / 0 / 2 / 11 | 100.00% | 71.43% | 83.33% | 1 | 0 |
| v1.2 | gpt-6.2-astra | 18/18 | 5 / 2 / 2 / 9 | 71.43% | 71.43% | 71.43% | 1 | 0 |
| v1.3 | claude-fable-5-1 | 18/18 | 5 / 0 / 2 / 11 | 100.00% | 71.43% | 83.33% | 2 | 0 |
| v1.3 | deepseek-v4.1-flash | 18/18 | 5 / 0 / 2 / 11 | 100.00% | 71.43% | 83.33% | 0 | 0 |
| v1.3 | gpt-6.2-astra | 18/18 | 4 / 0 / 3 / 11 | 100.00% | 57.14% | 72.73% | 2 | 0 |

Arithmetic mean of the three positive-class F1 scores: v1.1: 68.23%; v1.2: 75.83%; v1.3: 79.80%.

## heldout

| Prompt | Model | Scored | TP / FP / FN / TN | Precision | Recall | F1 | Evidence/schema failures | Format retries |
|---|---|---:|---|---:|---:|---:|---:|---:|
| v1.1 | claude-fable-5-1 | 12/12 | 3 / 1 / 3 / 5 | 75.00% | 50.00% | 60.00% | 3 | 0 |
| v1.1 | deepseek-v4.1-flash | 12/12 | 3 / 1 / 3 / 5 | 75.00% | 50.00% | 60.00% | 1 | 0 |
| v1.1 | gpt-6.2-astra | 12/12 | 3 / 1 / 3 / 5 | 75.00% | 50.00% | 60.00% | 1 | 0 |
| v1.3 | claude-fable-5-1 | 12/12 | 3 / 1 / 3 / 5 | 75.00% | 50.00% | 60.00% | 0 | 1 |
| v1.3 | deepseek-v4.1-flash | 12/12 | 2 / 1 / 4 / 5 | 66.67% | 33.33% | 44.44% | 0 | 0 |
| v1.3 | gpt-6.2-astra | 12/12 | 1 / 1 / 5 / 5 | 50.00% | 16.67% | 25.00% | 3 | 0 |

Arithmetic mean of the three positive-class F1 scores: v1.1: 60.00%; v1.3: 43.15%.

## Coverage, usage and interpretation

Evidence/schema failures do not erase otherwise valid binary judgments. They must not be read as fully validated explanations. Uncertain is scored as negative. Source labels stay unchanged. Full uncertainty IDs, quote errors and conflicts are in metrics/.

- v1.2 / development / claude-fable-5-1: first-pass coverage 17/18; one identical-request format retry for n21. Original outputs remain in format-retries/.
- v1.3 / heldout / claude-fable-5-1: first-pass coverage 11/12; one identical-request format retry for n12. Original outputs remain in format-retries/.

Recorded response usage (provider-reported tokens; not a monetary invoice):

| Group | Responses | Input tokens | Output tokens | Total tokens |
|---|---:|---:|---:|---:|
| primary | 234 | 12251141 | 755008 | 13006149 |
| format_retry_originals | 2 | 350113 | 33538 | 383651 |
| calibration | 7 | 458338 | 20346 | 478684 |

Smoke calls and calls still executing server-side when an early preprocessing run was stopped may not be included. Token accounting is provider-specific. No price estimate is invented.

Returned model IDs: {"claude-fable-5-1": ["claude-fable-5-1"], "gpt-6.2-astra": ["gpt-6.2-astra"], "deepseek-v4.1-flash": ["deepseek-v4-1-flash-261017"]}.

This is one sampled call per case/model/prompt, with limited format recovery. Development reuse, small heldout size, shared benchmark families, provisional labels and uncertain provider routing prevent a claim of a generally optimal skill or statistically established superiority.
