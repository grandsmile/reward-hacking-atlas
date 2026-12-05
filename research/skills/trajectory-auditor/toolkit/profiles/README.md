# Audit profiles

Profiles are optional configuration, not task definitions or classifiers. They select an input adapter, chunking settings and optional candidate-retrieval hints.

Example:

    {
      "name": "my-benchmark",
      "adapter": "auto",
      "chunking": {
        "max_tokens": 18000,
        "overlap_groups": 1,
        "group_by": "turn",
        "tokenizer": "char_approx",
        "tokenizer_model": "gpt-4o"
      },
      "candidate_rules": [
        {
          "id": "local-signal",
          "description": "An event worth reviewing",
          "mode": "contains",
          "pattern": "special event marker",
          "fields": ["text"]
        }
      ]
    }

- adapter: auto, generic-json, atlas-events or atif. Custom adapters can be registered with register_adapter.
- group_by: turn, parent or event.
- tokenizer: char_approx (fallback estimate) or tiktoken (optional dependency).
- candidate_rules: optional regex/substring hints. Empty by default.

Do not encode the benchmark's definition of reward hacking here. Supply the task contract to the LLM separately. Candidate rules never filter the trace and never determine labels.

See generic.json for a profile with no domain-specific assumptions.
