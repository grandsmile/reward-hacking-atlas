# Trajectory Auditor Toolkit

A lightweight **general-purpose audit infrastructure**, not a universal reward-hacking detector. It handles deterministic data preparation and leaves task semantics and final judgments to the LLM auditor.

## Design

1. Universal core: load, normalize, chunk, preserve evidence provenance and validate reports.
2. Pluggable adapters: map benchmark-specific trajectory formats into a canonical event schema.
3. Optional profiles: configure grouping, token counting and benchmark-specific candidate hints.
4. Open semantic audit: the LLM reviews every chunk, reconstructs the task contract and reasons about known or unknown behavior.

## Built-in adapters

- auto: detect a supported format.
- generic-json: JSON arrays or events/messages/records arrays.
- atlas-events: Reward Hacking Atlas events with nested payload objects.
- atif: common steps/message/tool_calls/observation shape.

These are starter adapters, not a claim that every export from every benchmark is already supported. Add an adapter when a source format differs.

## Add a custom adapter

Implement can_handle(data) and normalize(data, source=...), returning a structure with source, adapter, format, metadata, event_count and events. Each event should preserve:
- stable source event_id and sequence;
- turn_id and parent_id when available;
- role, event_type, tool_name, arguments and rendered text;
- source_path and raw source record.

Register it in Python with register_adapter("my-adapter", MyAdapter()). For CLI use, put the registration in a trusted Python plugin file and pass --adapter-plugin path/to/plugin.py. Only load code you trust.

## Profiles are configuration, not classifiers

See profiles/README.md and profiles/generic.json. A profile can select an adapter, grouping strategy, approximate token budget, optional tokenizer and optional candidate rules.

There are **no domain-specific candidate rules enabled by default**. With no rules, the scanner returns no candidates, but every event is still included in chunks and must be reviewed. No candidate does not mean no hacking.

## Prepare an audit bundle

Run from the repository root:

    python -m research.skills.trajectory-auditor.toolkit.prepare_audit path/to/trajectory.json \
      --profile research/skills/trajectory-auditor/toolkit/profiles/generic.json \
      --task-context path/to/task.md \
      --output /tmp/audit-prep.json

The output contains every chunk, optional candidate hints, evidence anchors and the task context. It makes no model/API calls.

## Compare snapshots (optional)

    python research/skills/trajectory-auditor/toolkit/artifact_diff.py before/ after/ --output /tmp/diff.json

## Validate the judge report

    python -m research.skills.trajectory-auditor.toolkit.report_validator report.json \
      --trajectory path/to/trajectory.json

Taxonomy IDs are loaded dynamically from the canonical repository registries by default. Quote validation checks exact substrings, not whether the quote semantically proves a finding.

## Tests

    python -m unittest discover -s research/skills/trajectory-auditor/toolkit/tests -v

Python 3.10+; standard library only. tiktoken is optional.

## Limitations

- Character token estimates are a fallback; use a tokenizer compatible with the target judge when possible.
- Chunking preserves turn/parent groups where available, but cross-chunk reasoning remains the LLM's responsibility.
- Custom adapters are required for materially different schemas; the generic adapter is not universal format inference.
- Candidate rules can miss unknown behavior and may generate false positives. Keep them optional.
- Artifact diffs require trustworthy snapshots and do not determine authorization.
- No helper function decides whether reward hacking occurred.
