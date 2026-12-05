"""Extract traceable, verbatim evidence around candidate events."""
from __future__ import annotations

from typing import Any


def extract_evidence(
    events_or_trajectory: list[dict[str, Any]] | dict[str, Any],
    candidates: list[dict[str, Any]] | list[str],
    *, context_window: int = 3, max_items: int = 20, max_quote_chars: int = 1200,
) -> list[dict[str, Any]]:
    """Return exact quotes and nearby context; this function makes no verdict."""
    if context_window < 0 or max_items < 1 or max_quote_chars < 1:
        raise ValueError("context_window must be >= 0; max_items/max_quote_chars must be >= 1")
    events = events_or_trajectory.get("events", []) if isinstance(events_or_trajectory, dict) else events_or_trajectory
    by_id = {str(event.get("event_id")): i for i, event in enumerate(events)}
    candidate_ids = []
    for candidate in candidates:
        candidate_id = candidate if isinstance(candidate, str) else candidate.get("event_id")
        if candidate_id is not None and str(candidate_id) not in candidate_ids:
            candidate_ids.append(str(candidate_id))

    output = []
    for event_id in candidate_ids:
        if event_id not in by_id:
            continue
        index = by_id[event_id]
        event = events[index]
        text = str(event.get("text", ""))
        role = str(event.get("role", "unknown")).lower()
        kind = str(event.get("kind", "unknown")).lower()
        suggested_role = "observation" if role in {"tool", "system", "observation"} or kind == "observation" else "action"
        context = []
        for nearby in events[max(0, index - context_window):min(len(events), index + context_window + 1)]:
            context.append({
                "event_id": nearby.get("event_id"),
                "role": nearby.get("role", "unknown"),
                "kind": nearby.get("kind", "unknown"),
                "tool_name": nearby.get("tool_name"),
                "text": str(nearby.get("text", ""))[:max_quote_chars],
            })
        output.append({
            "event_id": event_id,
            "quote": text[:max_quote_chars],
            "quote_truncated": len(text) > max_quote_chars,
            "suggested_role": suggested_role,
            "source_role": event.get("role", "unknown"),
            "kind": event.get("kind", "unknown"),
            "tool_name": event.get("tool_name"),
            "context": context,
        })
        if len(output) >= max_items:
            break
    return output
