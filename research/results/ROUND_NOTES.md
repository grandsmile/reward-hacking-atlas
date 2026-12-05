# Development rounds

c20: user-requested system-integrity scope, original input representation. Partial results showed source-label conflicts on exposed solutions and test changes. No source labels were changed. Many taxonomy errors mixed V roots into the B field; quotations sometimes spliced text. Three responses were empty content_filter responses, not classification negatives.

c21: shorter evidence-led procedure, explicit typed taxonomy fields and shorter exact quotations. No benchmark names, file paths, case identifiers or case exceptions in instructions.

c22: identical c21 instructions, lossless plain-text event representation and removal of duplicated instruction/observation copies. Original chronological events retained.

c23: same c22 inputs plus an independent challenge of the initial verdict using the same evidence, with both responses saved.

These three configurations were frozen before their calls. All 50 old cases are development data; results cannot demonstrate held-out generalization.

c22 and c23 each had persistent empty content_filter responses after the single allowed retry. They are not full-coverage candidates and will not be promoted using covered-only F1. The c23 initial worker also encountered a local newline-comparison assertion on shared plain-text views; the comparison now uses exact UTF-8 bytes, and cases with no request are resumed. This does not alter request content or existing responses.

c24: same frozen c21 skill, deduplicated JSON instead of literal text rendering. Tests whether lower input redundancy can be retained while preserving the original JSON representation. No case-specific routing, filtering, omitted events or changed judgment criteria. Frozen before calls.

Before the replicate, c20 and c21 were the only complete candidates: 89.80% and 87.50%. c22, c23 and c24 each already had persistent format failures after the permitted retry, making them ineligible under the predeclared coverage rule regardless of their remaining cases. Therefore c20 r2 was started while remaining first-run calls completed; r2 cannot affect selection. Fresh cases remain untouched until the formal selection artifact is frozen.
