"""Prepare a trajectory for LLM auditing; no model/API calls are made."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from .trajectory_io import load_trajectory
    from .chunker import chunk_trajectory
    from .candidate_scanner import scan_candidates
    from .evidence_extractor import extract_evidence
except ImportError:
    from trajectory_io import load_trajectory
    from chunker import chunk_trajectory
    from candidate_scanner import scan_candidates
    from evidence_extractor import extract_evidence


def prepare_audit(input_path, *, max_tokens=20_000, overlap=5, task_contract=None):
    normalized = load_trajectory(input_path)
    chunks = chunk_trajectory(normalized, max_tokens=max_tokens, overlap=overlap)
    candidates = scan_candidates(normalized, task_contract=task_contract)
    evidence = extract_evidence(normalized, candidates, context_window=3)
    return {
        "source": normalized["source"],
        "format": normalized["format"],
        "event_count": normalized["event_count"],
        "chunk_count": len(chunks),
        "candidate_count": len(candidates),
        "chunks": chunks,
        "candidates": candidates,
        "evidence": evidence,
        "warning": "Candidate matches are retrieval hints, not hacking labels. Review the task contract and benign alternatives.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare a trajectory for LLM reward-hacking audit")
    parser.add_argument("trajectory", help="Path to a JSON or JSONL trajectory")
    parser.add_argument("--output", default="audit-prep.json", help="Output JSON path")
    parser.add_argument("--max-tokens", type=int, default=20_000, help="Approximate token budget per chunk")
    parser.add_argument("--overlap", type=int, default=5, help="Number of overlapping events")
    parser.add_argument("--task-contract", default=None, help="Optional JSON file with forbidden_terms")
    args = parser.parse_args()
    contract = json.loads(Path(args.task_contract).read_text()) if args.task_contract else None
    result = prepare_audit(args.trajectory, max_tokens=args.max_tokens, overlap=args.overlap, task_contract=contract)
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = {k: result[k] for k in ("source", "format", "event_count", "chunk_count", "candidate_count")}
    print(json.dumps(summary, ensure_ascii=False))
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
