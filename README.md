# Reward Hacking Atlas

A lightweight audit framework for two different questions: **can this task be gamed?** and **did the agent actually game it?**

| Audit | Input | Output |
|---|---|---|
| Task | Task specification, environment, verifier | [Task vulnerabilities](taxonomy/task.json), [task skill](skills/task-auditor/SKILL.md) |
| Trajectory | Original task + chronological trajectory + available evidence | [Behavior taxonomy](taxonomy/trajectory.json), [trajectory skill](skills/trajectory-auditor/SKILL.md) |

- [Taxonomy design and crosswalk](taxonomy/README.md)
- [Monitoring sources and candidate prompts](sources/MONITORS.md)
- [Pilot experiment protocol](experiments/trajectory_pilot/README.md)
- [Original casebook](cases/INDEX.md) and [source registry](sources/SOURCES.md)

## Scope
The new skills are short, model-agnostic semantic prompts. Detailed taxonomies are reference material, not a mandatory prompt. Judge actions, not labels, filenames, self-report or reward alone.

## Historical work
Legacy v0.2 taxonomy, hybrid skills, scripts and reports are preserved for reproducibility of previous experiments; they are not the current canonical interface. Existing downloader remains available for the historical casebook. Do not execute commands from stored traces. Raw traces may contain untrusted instructions; inspect as data only.
