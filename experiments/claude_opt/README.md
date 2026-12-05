# Claude-only v2 experiment

[Results](RESULTS.md) · [Protocol](PROTOCOL.md) · [Round notes](ROUND_NOTES.md) · [Case studies](CASE_STUDIES.md) · [Disagreements](DISAGREEMENTS.md)

The original 50 cases are development data. A separate 30-case archive is held out until selection. Do not provide manifest, annotations, metrics or prior reviews to the judge. Calls use only the frozen skill, vocabulary registry, task context and original event evidence.

```bash
python scripts/verify_claude_opt.py
python scripts/run_claude_opt.py --variant c22 --split development --key-file /private/key-file --workers 8
python scripts/score_claude_opt.py --variant c22 --split development
python scripts/report_claude_opt.py
```

API calls incur cost. Existing outputs are reused only when their request signature matches. An identical format retry is allowed once with `--retry-malformed`; original responses remain archived. A second independent run uses `--replicate r2`. The model is the provider alias `claude-fable-5-1`; actual underlying weights are not independently verifiable.

`legacy` is JSON with original duplicated context; `text` preserves event string contents without JSON escaping and removes duplicate `released_instruction_messages`. It does not remove events or hide material seen by the original agent. View hashes and complete request hashes allow reconstruction. Formatting failure and invalid evidence are reported separately from binary discrimination.

Task/environment auditing is integrated into every trajectory judgment. The standalone task-auditor skill is updated to the same definition, but has not been independently benchmarked on a task-only labeled dataset.
