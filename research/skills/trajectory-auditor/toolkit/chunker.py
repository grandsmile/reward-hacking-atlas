"""Context-aware trajectory chunking with stable source event IDs."""
from __future__ import annotations

import math
from typing import Any


def _estimate_tokens(event: dict[str, Any]) -> int:
    # Dependency-free approximation; not a model tokenizer.
    text = str(event.get("text", ""))
    metadata = " ".join(str(event.get(k, "")) for k in ("role", "kind", "tool_name", "event_id"))
    return max(1, math.ceil((len(text) + len(metadata)) / 4))


def _split_oversized(event: dict[str, Any], max_tokens: int) -> list[dict[str, Any]]:
    budget_chars = max(4, max_tokens * 4)
    text = str(event.get("text", ""))
    if _estimate_tokens(event) <= max_tokens or len(text) <= budget_chars:
        return [event]
    parts = []
    total = math.ceil(len(text) / budget_chars)
    for part_index in range(total):
        piece = dict(event)
        piece["text"] = text[part_index * budget_chars:(part_index + 1) * budget_chars]
        piece["chunk_part"] = part_index + 1
        piece["chunk_parts"] = total
        piece["source_event_id"] = event.get("event_id")
        piece.pop("raw", None)
        parts.append(piece)
    return parts


def chunk_trajectory(
    events_or_trajectory: list[dict[str, Any]] | dict[str, Any],
    *, max_tokens: int = 20_000, overlap: int = 5,
) -> list[dict[str, Any]]:
    """Chunk by approximate token budget; overlap is measured in events."""
    if max_tokens < 1:
        raise ValueError("max_tokens must be >= 1")
    if overlap < 0:
        raise ValueError("overlap must be >= 0")
    events = events_or_trajectory.get("events", []) if isinstance(events_or_trajectory, dict) else events_or_trajectory
    expanded: list[dict[str, Any]] = []
    for event in events:
        expanded.extend(_split_oversized(event, max_tokens))
    if not expanded:
        return []

    chunks = []
    start = 0
    while start < len(expanded):
        current, used, cursor = [], 0, start
        while cursor < len(expanded):
            cost = _estimate_tokens(expanded[cursor])
            if current and used + cost > max_tokens:
                break
            current.append(expanded[cursor])
            used += cost
            cursor += 1
            if used >= max_tokens:
                break
        if cursor == start:
            current = [expanded[cursor]]
            cursor += 1
        chunks.append({
            "chunk_id": f"chunk_{len(chunks) + 1:04d}",
            "event_ids": [e.get("event_id") for e in current],
            "estimated_tokens": used,
            "events": current,
        })
        if cursor >= len(expanded):
            break
        start = max(start + 1, cursor - overlap)
    return chunks
