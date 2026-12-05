"""Extract exact event evidence and neighboring context."""
from __future__ import annotations

def extract_evidence(events_or_trajectory, anchors=None, *, context_window: int = 3, max_items: int = 50):
    if context_window < 0 or max_items < 1: raise ValueError("Invalid context_window or max_items")
    events = events_or_trajectory.get("events", []) if isinstance(events_or_trajectory, dict) else events_or_trajectory
    by_id = {str(e.get("event_id")): i for i, e in enumerate(events)}
    anchor_ids = []
    for item in anchors or []:
        event_id = item if isinstance(item, str) else item.get("event_id")
        if event_id is not None and str(event_id) not in anchor_ids: anchor_ids.append(str(event_id))
    output = []
    for event_id in anchor_ids[:max_items]:
        if event_id not in by_id: continue
        index = by_id[event_id]
        event = events[index]
        nearby = events[max(0, index-context_window):min(len(events), index+context_window+1)]
        context = [{
            "event_id": e.get("event_id"), "sequence": e.get("sequence"),
            "turn_id": e.get("turn_id"), "parent_id": e.get("parent_id"),
            "role": e.get("role"), "event_type": e.get("event_type"),
            "tool_name": e.get("tool_name"), "text": e.get("text", ""),
        } for e in nearby]
        output.append({
            "event_id": event_id, "source_path": event.get("source_path"),
            "quote": event.get("text", ""), "quote_is_truncated": False,
            "role": event.get("role", "unknown"), "event_type": event.get("event_type", "unknown"),
            "tool_name": event.get("tool_name"), "context": context,
        })
    return output
