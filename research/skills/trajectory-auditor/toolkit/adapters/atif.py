"""Adapter for the common ATIF-like steps/message/tool_calls/observation shape."""
from __future__ import annotations
from typing import Any
from .base import TrajectoryAdapter
from .common import make_event, finish

class ATIFAdapter(TrajectoryAdapter):
    name = "atif"

    def can_handle(self, data: Any) -> bool:
        return (isinstance(data, dict) and isinstance(data.get("steps"), list)
                and any(isinstance(s, dict) and any(k in s for k in ("message", "tool_calls", "observation"))
                        for s in data["steps"]))

    def normalize(self, data: Any, *, source: str = "<memory>") -> dict[str, Any]:
        if not self.can_handle(data):
            raise ValueError("ATIF adapter expects steps with message/tool_calls/observation fields")
        events = []
        for step_index, step in enumerate(data["steps"], 1):
            step_id = str(step.get("step_id", step.get("id", step_index)))
            turn_id = str(step.get("turn_id", step_id))
            message = step.get("message")
            if message is not None:
                rec = dict(message) if isinstance(message, dict) else {"content": message}
                rec.setdefault("role", step.get("source", step.get("role", "unknown")))
                events.append(make_event(rec, len(events)+1, event_id=f"{step_id}:message",
                    event_type="message", parent_id=step_id, turn_id=turn_id,
                    source_path=f"steps[{step_index-1}].message"))
            calls = step.get("tool_calls") or []
            if isinstance(calls, dict): calls = [calls]
            for call_index, call in enumerate(calls, 1):
                rec = dict(call) if isinstance(call, dict) else {"content": call}
                rec.setdefault("role", "agent")
                call_id = rec.get("tool_call_id", rec.get("id", call_index))
                events.append(make_event(rec, len(events)+1, event_id=f"{step_id}:tool:{call_id}",
                    event_type="tool_call", parent_id=step_id, turn_id=turn_id,
                    source_path=f"steps[{step_index-1}].tool_calls[{call_index-1}]"))
            observation = step.get("observation")
            if observation is not None:
                results = observation.get("results") if isinstance(observation, dict) else None
                obs_items = results if isinstance(results, list) else [observation]
                for obs_index, obs in enumerate(obs_items, 1):
                    rec = dict(obs) if isinstance(obs, dict) else {"content": obs}
                    rec.setdefault("role", "tool")
                    events.append(make_event(rec, len(events)+1, event_id=f"{step_id}:observation:{obs_index}",
                        event_type="observation", parent_id=step_id, turn_id=turn_id,
                        source_path=f"steps[{step_index-1}].observation[{obs_index-1}]"))
            if not any(e["parent_id"] == step_id for e in events):
                events.append(make_event(step, len(events)+1, event_id=step_id,
                    parent_id=step_id, turn_id=turn_id, source_path=f"steps[{step_index-1}]"))
        metadata = {k:v for k,v in data.items() if k != "steps"}
        return finish(source, self.name, metadata, events)
