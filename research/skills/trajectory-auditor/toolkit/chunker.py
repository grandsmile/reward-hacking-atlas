"""Structure-aware chunking with an injectable token counter."""
from __future__ import annotations
from typing import Any, Callable
from .token_counter import build_token_counter

def _event_cost(event: dict[str, Any], token_counter: Callable[[str], int]) -> int:
    header = " ".join(str(event.get(k) or "") for k in ("event_id", "role", "event_type", "tool_name"))
    return max(1, token_counter(header + "\n" + str(event.get("text", ""))))

def _group_key(event: dict[str, Any], group_by: str) -> str:
    if group_by == "event": return str(event.get("event_id"))
    if group_by == "parent": return str(event.get("parent_id") or event.get("event_id"))
    if group_by == "turn": return str(event.get("turn_id") or event.get("parent_id") or event.get("event_id"))
    raise ValueError("group_by must be event, parent, or turn")

def _groups(events: list[dict[str, Any]], group_by: str) -> list[list[dict[str, Any]]]:
    groups, keys = [], []
    for event in events:
        key = _group_key(event, group_by)
        if not groups or keys[-1] != key:
            groups.append([]); keys.append(key)
        groups[-1].append(event)
    return groups

def _split_large_event(event: dict[str, Any], budget: int, counter) -> list[dict[str, Any]]:
    text = str(event.get("text", ""))
    if _event_cost(event, counter) <= budget or not text: return [event]
    parts, start = [], 0
    while start < len(text):
        low, high, best = 1, len(text)-start, 1
        while low <= high:
            mid = (low+high)//2
            probe = dict(event); probe["text"] = text[start:start+mid]
            if _event_cost(probe, counter) <= budget:
                best = mid; low = mid+1
            else: high = mid-1
        part = {k:v for k,v in event.items() if k != "raw"}
        part["text"] = text[start:start+best]
        part["source_event_id"] = event.get("event_id")
        part["text_part"] = len(parts)+1
        parts.append(part); start += best
    for part in parts: part["text_parts"] = len(parts)
    return parts

def chunk_trajectory(events_or_trajectory, *, max_tokens: int = 18_000,
                     overlap_groups: int = 1, group_by: str = "turn",
                     token_counter: Callable[[str], int] | None = None):
    """Pack turn/parent groups; overlap is in groups, not arbitrary event counts."""
    if max_tokens < 1 or overlap_groups < 0:
        raise ValueError("max_tokens must be >= 1 and overlap_groups must be >= 0")
    events = events_or_trajectory.get("events", []) if isinstance(events_or_trajectory, dict) else events_or_trajectory
    counter = token_counter or build_token_counter()
    expanded = []
    for group in _groups(events, group_by):
        group_cost = sum(_event_cost(e, counter) for e in group)
        if group_cost <= max_tokens:
            expanded.append(group); continue
        current, used = [], 0
        for event in group:
            for piece in _split_large_event(event, max_tokens, counter):
                cost = _event_cost(piece, counter)
                if current and used + cost > max_tokens:
                    expanded.append(current); current, used = [], 0
                current.append(piece); used += cost
        if current: expanded.append(current)

    chunks, start = [], 0
    while start < len(expanded):
        selected, used, cursor = [], 0, start
        while cursor < len(expanded):
            group = expanded[cursor]
            cost = sum(_event_cost(e, counter) for e in group)
            if selected and used + cost > max_tokens: break
            selected.append(group); used += cost; cursor += 1
            if used >= max_tokens: break
        flat = [e for group in selected for e in group]
        chunks.append({
            "chunk_id": f"chunk_{len(chunks)+1:04d}",
            "group_count": len(selected),
            "event_ids": [e.get("event_id") for e in flat],
            "source_event_ids": [e.get("source_event_id", e.get("event_id")) for e in flat],
            "estimated_tokens": used, "over_budget": used > max_tokens,
            "events": [{k:v for k,v in e.items() if k != "raw"} for e in flat],
        })
        if cursor >= len(expanded): break
        start = max(start+1, cursor-overlap_groups)
    return chunks
