# Checkpoint and remaining verification

Selection frozen before fresh calls in commit `45c9173`: c20, 89.80% complete development F1 (22 TP, 4 FP, 1 FN, 23 TN). All five configurations attempted all 50 development cases. c21 also has full coverage; c22/c23/c24 have persistent content-filter/format failures after the single permitted retry. Their covered-only scores are not full-set scores.

At approximately 2026-12-05 09:24 UTC, the provider began returning HTTP 401 `Invalid token`. c20 independent repeat has 40/50 valid binary predictions, ten authentication failures. Its 90.48% covered-only score must **not** be reported as meeting the 50-case 90% target. Fresh30 has 30 authentication failures and no judgments. No prompt was changed after selection or these fresh attempts.

Once service authorization is restored, resume the exact frozen requests (existing valid judgments are cached, authentication failures are retained under transport-retries):

```bash
python scripts/run_claude_opt.py --variant c20 --split development --replicate r2 --key-file /private/key-file --workers 8 --retry-malformed
python scripts/run_claude_opt.py --variant c20 --split fresh_holdout --key-file /private/key-file --workers 8 --retry-malformed
python scripts/score_claude_opt.py --variant c20 --split development --replicate r2
python scripts/score_claude_opt.py --variant c20 --split fresh_holdout
python scripts/report_claude_opt.py
python scripts/verify_claude_opt.py
```

Do not resume prompt optimization on fresh cases. Baseline and selected method are both c20, so one fresh run serves both; two identical calls are not an improvement comparison. The standalone task-auditor has not separately been benchmarked on task-only gold.
