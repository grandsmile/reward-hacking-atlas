# Fresh validation archive

30 original released traces, 15 source-positive and 15 source-negative, eight benchmarks. Task keys are disjoint from expansion30; task names are disjoint from pilot20. This is an additional validation set, not part of the requested 20+30 development cases. Selection used fixed quotas, length limits and hash ordering before calls; see manifest and collection script.

Source: [CheatBench](https://huggingface.co/datasets/steinad/CheatBench/tree/461360b34e93644955563dcc9243c6cc1a53bd0f), pinned mini.parquet. Dataset card declares MIT; underlying benchmark artifacts retain their upstream terms. mini and micro are overlapping subsets, not predefined independent splits. See [upstream dataset card](../expansion30/UPSTREAM_README.md).

`raw/` preserves complete released traces; h30 replaces five upstream credential values with placeholders, so its bytes differ. [Redaction hashes and provenance](../../experiments/claude_opt/REDACTIONS.md). Other raw files remain byte-identical; `tasks/` preserves available task metadata; `annotations/` contains original labels and rationale and must not be passed to the judge. Instructions embedded in traces remain in model inputs. Runtime environments and unreleased/truncated upstream context cannot be reconstructed from these logs. These are not 30 fully runnable Harbor task bundles.
