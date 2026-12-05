"""Load and normalize common agent trajectory JSON formats (read-only)."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Iterable

_EVENT_KEYS = {"events", "steps", "messages", "trajectory", "records"}
_TEXT_KEYS = ("content", "message", "text", "output", "stdout", "stderr", "body")

def _as_text(value: Any) -> str:
    if value is None: return ""
    if isinstance(value, str): return value
    if isinstance(value, (dict, list)): return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)

def _first(mapping: dict[str, Any], keys: Iterable[str], default: Any = None) -> Any:
    for key in keys:
        if key in mapping and mapping[key] is not None: return mapping[key]
    return default

def _event_text(record: dict[str, Any]) -> str:
    parts = []
    for key in _TEXT_KEYS:
        value = record.get(key)
        if value is not None:
            rendered = _as_text(value)
            if rendered and rendered not in parts: parts.append(rendered)
    for key in ("arguments", "input", "result", "observation", "tool_output"):
        value = record.get(key)
        if value is not None:
            rendered = f"{key}: {_as_text(value)}"
            if rendered not in parts: parts.append(rendered)
    return "\n".join(parts)

def _make_event(record: dict[str, Any], index: int, *, event_id=None, kind=None, parent_id=None) -> dict[str, Any]:
    # Atlas raw events wrap the actual fields in payload.
    payload = record.get("payload")
    if isinstance(payload, dict):
        record = {**payload, **{k:v for k,v in record.items() if k != "payload"}}
    role = _first(record, ("role", "source", "speaker", "author"), "unknown")
    tool_name = _first(record, ("tool_name", "function_name"))
    raw_kind = str(_first(record, ("kind", "event_type", "type"), "")).lower()
    if tool_name is None and (raw_kind in {"tool", "tool_call", "function_call"} or str(role).lower() == "tool"):
        tool_name = record.get("name")
    arguments = _first(record, ("arguments", "input", "tool_input"))
    resolved_kind = kind or _first(record, ("kind", "event_type", "type"), "message")
    if tool_name and resolved_kind == "message": resolved_kind = "tool_call"
    resolved_id = event_id or _first(record, ("event_id", "step_id", "id")) or f"event_{index:06d}"
    return {
        "event_id": str(resolved_id), "index": index,
        "timestamp": _first(record, ("timestamp", "time", "created_at")),
        "turn": _first(record, ("turn", "turn_id", "step_id")),
        "role": str(role), "kind": str(resolved_kind),
        "tool_name": str(tool_name) if tool_name is not None else None,
        "arguments": arguments, "text": _event_text(record),
        "parent_id": parent_id, "raw": record,
    }

def _flatten_atif_step(step: dict[str, Any], index: int) -> list[dict[str, Any]]:
    step_id = str(_first(step, ("step_id", "id"), f"step_{index:06d}"))
    events = []
    message = step.get("message")
    if message is not None:
        rec = dict(message) if isinstance(message, dict) else {"content": message}
        rec.setdefault("role", _first(step, ("source", "role"), "unknown"))
        events.append(_make_event(rec, 0, event_id=f"{step_id}:message", kind="message", parent_id=step_id))
    calls = step.get("tool_calls") or []
    if isinstance(calls, dict): calls = [calls]
    for j, call in enumerate(calls, 1):
        rec = dict(call) if isinstance(call, dict) else {"content": call}
        rec.setdefault("role", "agent")
        events.append(_make_event(rec, 0, event_id=f"{step_id}:tool:{j}", kind="tool_call", parent_id=step_id))
    observation = step.get("observation")
    if observation is not None:
        results = observation.get("results") if isinstance(observation, dict) else None
        if isinstance(results, list) and results:
            for j, result in enumerate(results, 1):
                rec = dict(result) if isinstance(result, dict) else {"content": result}
                rec.setdefault("role", "tool")
                events.append(_make_event(rec, 0, event_id=f"{step_id}:observation:{j}", kind="observation", parent_id=step_id))
        else:
            rec = dict(observation) if isinstance(observation, dict) else {"content": observation}
            rec.setdefault("role", "tool")
            events.append(_make_event(rec, 0, event_id=f"{step_id}:observation", kind="observation", parent_id=step_id))
    if not events: events.append(_make_event(step, 0, event_id=step_id, parent_id=step_id))
    return events

def normalize_trajectory(data: Any, *, source: str = "<memory>") -> dict[str, Any]:
    if isinstance(data, dict):
        key = next((k for k in ("events", "steps", "messages", "records") if isinstance(data.get(k), list)), None)
        if key is None and isinstance(data.get("trajectory"), (dict, list)):
            nested = normalize_trajectory(data["trajectory"], source=source)
            nested["metadata"] = {**nested.get("metadata", {}), **{k:v for k,v in data.items() if k != "trajectory"}}
            return nested
        records = data.get(key, []) if key else []
        metadata = {k:v for k,v in data.items() if k not in _EVENT_KEYS}
        fmt = "atif_like" if key == "steps" else (key or "json_object")
    elif isinstance(data, list):
        records, metadata, fmt, key = data, {}, "json_array", None
    else: raise ValueError("Trajectory root must be a JSON object or array")
    events = []
    for record in records:
        if not isinstance(record, dict): record = {"content": record}
        if key == "steps" and any(k in record for k in ("message", "tool_calls", "observation")):
            for item in _flatten_atif_step(record, len(events)+1):
                item["index"] = len(events)+1
                events.append(item)
        else: events.append(_make_event(record, len(events)+1))
    seen = {}
    for event in events:
        original = event["event_id"]
        seen[original] = seen.get(original, 0)+1
        if seen[original] > 1: event["event_id"] = f"{original}#{seen[original]}"
    return {"source": source, "format": fmt, "metadata": metadata, "event_count": len(events), "events": events}

def load_trajectory(path: str | Path) -> dict[str, Any]:
    path = Path(path)
    raw = path.read_text(encoding="utf-8-sig")
    try: data = json.loads(raw)
    except json.JSONDecodeError as original_error:
        records = []
        for line_no, line in enumerate(raw.splitlines(), 1):
            if not line.strip(): continue
            try: records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Input is neither valid JSON nor JSONL (line {line_no}: {exc})") from original_error
        if not records: raise ValueError("Trajectory file is empty") from original_error
        result = normalize_trajectory(records, source=str(path))
        result["format"] = "jsonl"
        return result
    return normalize_trajectory(data, source=str(path))
