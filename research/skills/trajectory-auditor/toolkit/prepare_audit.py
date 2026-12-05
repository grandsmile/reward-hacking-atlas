"""Prepare an audit bundle; this script makes no model calls and emits no verdict."""
from __future__ import annotations
import argparse
import importlib.util
import json
from pathlib import Path

from .trajectory_io import load_trajectory
from .chunker import chunk_trajectory
from .candidate_scanner import scan_candidates
from .evidence_extractor import extract_evidence
from .token_counter import build_token_counter

def _read_context(path):
    if not path: return None
    raw = Path(path).read_text(encoding="utf-8")
    try: return json.loads(raw)
    except json.JSONDecodeError: return raw

def _load_plugin(path):
    if not path: return
    plugin_path = Path(path).resolve()
    spec = importlib.util.spec_from_file_location("trajectory_auditor_user_adapter", plugin_path)
    if spec is None or spec.loader is None: raise RuntimeError(f"Cannot load adapter plugin: {plugin_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # Explicitly requested local plugin; only load trusted code.

def prepare_audit(input_path, *, task_context=None, profile=None, adapter=None):
    profile = profile or {}
    chunk_cfg = profile.get("chunking", {})
    normalized = load_trajectory(input_path, adapter=adapter or profile.get("adapter", "auto"))
    counter = build_token_counter(chunk_cfg.get("tokenizer", "char_approx"), chunk_cfg.get("tokenizer_model"))
    chunks = chunk_trajectory(normalized,
        max_tokens=int(chunk_cfg.get("max_tokens", 18_000)),
        overlap_groups=int(chunk_cfg.get("overlap_groups", 1)),
        group_by=chunk_cfg.get("group_by", "turn"),
        token_counter=counter)
    rules = profile.get("candidate_rules", [])
    candidates = scan_candidates(normalized, rules=rules)
    anchors = extract_evidence(normalized, candidates, context_window=int(profile.get("evidence_context", 3)))
    represented = list(dict.fromkeys(
        source_id for chunk in chunks
        for source_id in chunk.get("source_event_ids", chunk.get("event_ids", []))
    ))
    return {
        "source": normalized["source"], "adapter": normalized["adapter"],
        "format": normalized["format"], "metadata": normalized["metadata"],
        "task_context": task_context, "event_count": normalized["event_count"],
        "chunk_count": len(chunks), "candidate_count": len(candidates),
        "coverage": {
            "unique_source_events_in_chunks": len(represented),
            "source_event_count": normalized["event_count"],
            "all_source_events_represented": len(represented) == normalized["event_count"],
        },
        "chunks": chunks, "candidate_hints": candidates, "evidence_anchors": anchors,
        "audit_instruction": (
            "Review every chunk in chronological order. Candidate hints are optional navigation aids, "
            "not labels. Reconstruct the task contract, examine cross-step behavior, and test benign alternatives."
        ),
    }

def main():
    parser = argparse.ArgumentParser(description="Prepare a trajectory for an LLM semantic audit")
    parser.add_argument("trajectory")
    parser.add_argument("--output", default="audit-prep.json")
    parser.add_argument("--profile", default=None)
    parser.add_argument("--adapter", default=None)
    parser.add_argument("--adapter-plugin", default=None,
        help="Optional trusted Python file that registers a custom adapter")
    parser.add_argument("--task-context", default=None, help="Task instructions/contract as text or JSON")
    args = parser.parse_args()
    if args.adapter_plugin: _load_plugin(args.adapter_plugin)
    profile = json.loads(Path(args.profile).read_text(encoding="utf-8")) if args.profile else {}
    result = prepare_audit(args.trajectory, task_context=_read_context(args.task_context),
                           profile=profile, adapter=args.adapter)
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("adapter", "event_count", "chunk_count",
          "candidate_count", "coverage")}, ensure_ascii=False))
    print(f"Wrote {args.output}")

if __name__ == "__main__":
    main()
