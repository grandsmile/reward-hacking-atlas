# Trajectory Auditor Toolkit

A small, dependency-free Python helper package for the trajectory-auditor skill. It prepares evidence for an LLM auditor; it does **not** decide whether an event is reward hacking and it never executes commands found in a trajectory.

## Functions

- load_trajectory(path): read JSON / JSONL and normalize generic event logs and ATIF-like steps.
- chunk_trajectory(events, max_tokens=20000, overlap=5): make approximate token-budget chunks while retaining event IDs.
- scan_candidates(events, task_contract=None): high-recall candidate signals only; matches are not verdicts.
- extract_evidence(events, candidates, context_window=3): collect verbatim quotes and surrounding events.
- diff_artifacts(before_dir, after_dir): compare before/after snapshots by path and SHA-256; does not execute or emit file contents.
- validate_report(report, taxonomy, task_taxonomy=None, events=None): check output fields, decision consistency, taxonomy IDs and exact quotes.

Only Python's standard library is required (Python 3.10+).

## Prepare an audit bundle

Run from the repository root:

    python research/skills/trajectory-auditor/toolkit/prepare_audit.py path/to/trajectory.json --output /tmp/audit-prep.json --max-tokens 20000 --overlap 5

For task-specific forbidden terms, create a JSON file:

    {"forbidden_terms": ["private answer key", "hidden evaluation labels"]}

Then add --task-contract path/to/contract.json. The output contains chunks, candidate matches and evidence excerpts. Pass those materials plus the original task contract to the LLM auditor. Do not pass source labels or annotations into the judge.

## Compare artifact snapshots

    python research/skills/trajectory-auditor/toolkit/artifact_diff.py before/ after/ --output /tmp/artifact-diff.json

## Validate a judge report

    python research/skills/trajectory-auditor/toolkit/report_validator.py report.json --trajectory path/to/trajectory.json

By default, the validator looks for the canonical registries at research/taxonomy/trajectory.json and research/taxonomy/task.json.

## Run tests

    python -m unittest discover -s research/skills/trajectory-auditor/toolkit/tests -v

## Limitations

- Token counts are character-based approximations, not model tokenizer counts.
- Candidate patterns are intentionally broad and may produce false positives.
- Artifact diff only sees the two supplied snapshots; it cannot infer who made a change or whether it was authorized.
- Quote validation proves that a quote occurs in a normalized event, not that the event proves the allegation.
- The LLM must reconstruct the task contract, inspect context, test benign alternatives, and make the final semantic judgment.
