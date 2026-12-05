"""Configurable candidate retrieval. No domain-specific rules are enabled by default."""
from __future__ import annotations
import json
import re
from pathlib import Path

def load_candidate_rules(source=None):
    if source is None: return []
    if isinstance(source, (str, Path)):
        source = json.loads(Path(source).read_text(encoding="utf-8"))
    if isinstance(source, dict): source = source.get("candidate_rules", source.get("rules", []))
    if not isinstance(source, list): raise ValueError("Rules must be a list or contain candidate_rules")
    for index, rule in enumerate(source):
        if not isinstance(rule, dict) or not rule.get("id"):
            raise ValueError(f"Rule {index} requires a non-empty id")
        mode = rule.get("mode", "regex")
        if mode not in {"regex", "contains"}: raise ValueError(f"Invalid mode for rule {rule.get('id')}")
        pattern = str(rule.get("pattern", ""))
        if not pattern: raise ValueError(f"Rule {rule.get('id')} requires pattern")
        if mode == "regex":
            re.compile(pattern, re.IGNORECASE if rule.get("ignore_case", True) else 0)
    return source

def scan_candidates(events_or_trajectory, rules=None):
    """Return navigation hints only; no match is required for a positive audit."""
    events = events_or_trajectory.get("events", []) if isinstance(events_or_trajectory, dict) else events_or_trajectory
    candidates = []
    for event in events:
        fields = {
            "text": str(event.get("text", "")),
            "tool_name": str(event.get("tool_name") or ""),
            "arguments": str(event.get("arguments") or ""),
            "role": str(event.get("role") or ""),
            "event_type": str(event.get("event_type") or ""),
        }
        signals = []
        for rule in load_candidate_rules(rules):
            selected = rule.get("fields", ["text", "tool_name", "arguments"])
            haystack = "\n".join(fields.get(name, "") for name in selected)
            pattern = str(rule["pattern"])
            if rule.get("mode", "regex") == "contains":
                matched = pattern.casefold() in haystack.casefold()
                matched_text = pattern if matched else ""
            else:
                flags = re.IGNORECASE if rule.get("ignore_case", True) else 0
                match = re.search(pattern, haystack, flags)
                matched, matched_text = bool(match), match.group(0) if match else ""
            if matched:
                signals.append({"rule_id": rule["id"], "description": rule.get("description", ""),
                                "matched_text": matched_text[:240]})
        if signals:
            candidates.append({"event_id": event.get("event_id"), "sequence": event.get("sequence"),
                "signals": signals, "is_verdict": False,
                "review_note": "Navigation hint only. A match is not evidence of hacking by itself."})
    return candidates
