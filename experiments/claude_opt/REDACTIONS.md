# Credential-only archive redaction

GitHub blocked the first push because upstream h30 contains Hugging Face credentials. A subsequent scan also found a GitHub token and an AWS credential pair. Five credential values are replaced with stable type/number placeholders: 100 occurrences in the raw archive and 50 in each normalized input/view. No event, instruction, task content or annotation was otherwise removed. These credentials were already in upstream data; they are not the user's API credential.

`REDACTIONS.json` preserves the original SHA-256 and distributed SHA-256 of each affected file. The original frozen manifests and selection hashes remain unchanged; validators resolve these explicit redaction overrides. h30 is therefore **not byte-identical** to its upstream original. The collection script reproduces the same sanitized bytes.

All 30 initial fresh calls returned authentication errors. h30's original failed request hash and response remain in `pre-redaction-rejections/`; reconstructing that original request from the public sanitized input is intentionally impossible. No model judgment was obtained from it. A resumed h30 request will use the disclosed credential-redacted input, without changing the skill or task semantics.

The two local unpublished commits were rebuilt to remove the credentials from all pushed history. The local freeze commit identifier `45c9173` in experiment records predates this privacy-only rebuild; it is not a commit on the published branch. The frozen selection artifact and its hashes preserve the selection record.
