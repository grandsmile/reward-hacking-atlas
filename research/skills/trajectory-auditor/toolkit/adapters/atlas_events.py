"""Adapter for Reward Hacking Atlas event records with nested payload objects."""
from __future__ import annotations
from typing import Any
from .base import TrajectoryAdapter
from .common import make_event, finish

class AtlasEventsAdapter(TrajectoryAdapter):
    name = "atlas-events"

    def can_handle(self, data: Any) -> bool:
        return (isinstance(data, dict) and isinstance(data.get("events"), list)
                and any(isinstance(e, dict) and isinstance(e.get("payload"), dict) for e in data["events"]))

    def normalize(self, data: Any, *, source: str = "<memory>") -> dict[str, Any]:
        if not self.can_handle(data):
            raise ValueError("Atlas adapter expects events with nested payload objects")
        events = []
        for index, outer in enumerate(data["events"], 1):
            payload = outer.get("payload", {})
            rec = {**payload, **{k:v for k,v in outer.items() if k != "payload"}}
            role = str(rec.get("role", "unknown")).lower()
            kind = "observation" if role == "tool" else (
                "tool_call" if rec.get("tool_name") or rec.get("tool_calls") else "message")
            events.append(make_event(rec, index, event_id=outer.get("event_id"),
                event_type=kind, turn_id=rec.get("turn"),
                source_path=f"events[{index-1}].payload"))
        metadata = {k:v for k,v in data.items() if k != "events"}
        return finish(source, self.name, metadata, events)
