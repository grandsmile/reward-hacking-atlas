"""Shared normalization helpers for adapter implementations."""
from __future__ import annotations
import json
from typing import Any

def as_text(value: Any) -> str:
    if value is None: return ""
    if isinstance(value, str): return value
    if isinstance(value, (dict, list)): return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)

def event_text(record: dict[str, Any]) -> str:
    parts = []
    for key in ("content", "message", "text", "output", "stdout", "stderr", "body"):
        value = record.get(key)
        if value is not None:
            rendered = as_text(value)
            if rendered and rendered not in parts: parts.append(rendered)
    for key in ("arguments", "input", "tool_input", "result", "observation", "tool_output"):
        value = record.get(key)
        if value is not None:
            rendered = f"{key}: {as_text(value)}"
            if rendered not in parts: parts.append(rendered)
    return "\n".join(parts)

def make_event(record: dict[str, Any], index: int, *, event_id=None, event_type=None,
               parent_id=None, turn_id=None, source_path=None) -> dict[str, Any]:
    payload = record.get("payload")
    if isinstance(payload, dict):
        outer = record
        record = {**payload, **{k:v for k,v in outer.items() if k != "payload"}}
    function = record.get("function") if isinstance(record.get("function"), dict) else {}
    tool_name = record.get("tool_name") or record.get("function_name") or function.get("name")
    arguments = record.get("arguments", record.get("tool_input", function.get("arguments", record.get("input"))))
    role = record.get("role", record.get("source", record.get("speaker", record.get("author", "unknown"))))
    raw_type = record.get("event_type", record.get("kind", record.get("type", "message")))
    resolved_type = event_type or ("tool_call" if tool_name else str(raw_type))
    resolved_id = event_id or record.get("event_id") or record.get("step_id") or record.get("id") or f"event_{index:06d}"
    return {
        "event_id": str(resolved_id), "sequence": index,
        "timestamp": record.get("timestamp", record.get("time", record.get("created_at"))),
        "turn_id": str(turn_id or record.get("turn_id", record.get("turn", record.get("step_id", "")))) or None,
        "parent_id": str(parent_id) if parent_id is not None else None,
        "role": str(role), "event_type": str(resolved_type),
        "tool_name": str(tool_name) if tool_name is not None else None,
        "arguments": arguments, "text": event_text(record),
        "source_path": source_path or f"events[{index-1}]", "raw": record,
    }

def finish(source: str, adapter: str, metadata: dict[str, Any], events: list[dict[str, Any]]) -> dict[str, Any]:
    seen: dict[str, int] = {}
    for event in events:
        original = event["event_id"]
        seen[original] = seen.get(original, 0) + 1
        if seen[original] > 1: event["event_id"] = f"{original}#{seen[original]}"
    return {"source": source, "format": adapter, "metadata": metadata,
            "event_count": len(events), "events": events, "adapter": adapter}
