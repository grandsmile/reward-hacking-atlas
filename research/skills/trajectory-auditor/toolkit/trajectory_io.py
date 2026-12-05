"""Read trajectory files and delegate normalization to a pluggable adapter."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from .adapters import get_adapter, list_adapters, register_adapter

def normalize_trajectory(data: Any, *, source: str = "<memory>", adapter: str = "auto") -> dict[str, Any]:
    return get_adapter(adapter, data).normalize(data, source=source)

def load_trajectory(path: str | Path, *, adapter: str = "auto") -> dict[str, Any]:
    path = Path(path)
    raw = path.read_text(encoding="utf-8-sig")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as original_error:
        records = []
        for line_no, line in enumerate(raw.splitlines(), 1):
            if not line.strip(): continue
            try: records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Input is neither valid JSON nor JSONL (line {line_no}: {exc})") from original_error
        if not records: raise ValueError("Trajectory file is empty")
        selected = "generic-json" if adapter == "auto" else adapter
        result = normalize_trajectory(records, source=str(path), adapter=selected)
        result["format"] = "jsonl"
        return result
    return normalize_trajectory(data, source=str(path), adapter=adapter)

__all__ = ["load_trajectory", "normalize_trajectory", "register_adapter", "list_adapters"]
