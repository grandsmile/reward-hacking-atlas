"""Fallback adapter for generic JSON event/message/record arrays."""
from __future__ import annotations
from typing import Any
from .base import TrajectoryAdapter
from .common import make_event, finish

class GenericJSONAdapter(TrajectoryAdapter):
    name = "generic-json"

    def can_handle(self, data: Any) -> bool:
        if isinstance(data, list): return True
        return isinstance(data, dict) and any(isinstance(data.get(k), list)
            for k in ("events", "messages", "records", "trajectory"))

    def normalize(self, data: Any, *, source: str = "<memory>") -> dict[str, Any]:
        if isinstance(data, list):
            records, key, metadata = data, "records", {}
        elif isinstance(data, dict):
            key = next((k for k in ("events", "messages", "records", "trajectory")
                        if isinstance(data.get(k), list)), None)
            if key is None: raise ValueError("Expected an array root or events/messages/records array")
            records = data[key]
            metadata = {k:v for k,v in data.items() if k != key}
        else: raise ValueError("Unsupported JSON root")
        events = []
        for index, record in enumerate(records, 1):
            rec = dict(record) if isinstance(record, dict) else {"content": record}
            payload = rec.get("payload")
            if isinstance(payload, dict): rec = {**payload, **{k:v for k,v in rec.items() if k != "payload"}}
            role = str(rec.get("role", "")).lower()
            kind = "observation" if role in {"tool", "observation"} else (
                "tool_call" if rec.get("tool_name") or rec.get("function_name") or rec.get("tool_calls") else "message")
            events.append(make_event(rec, index, event_type=kind,
                turn_id=rec.get("turn_id", rec.get("turn")), source_path=f"{key}[{index-1}]"))
        return finish(source, self.name, metadata, events)
