"""Adapter contract: map one source format to canonical events without executing trace content."""
from __future__ import annotations
from typing import Any

class TrajectoryAdapter:
    name = "base"

    def can_handle(self, data: Any) -> bool:
        raise NotImplementedError

    def normalize(self, data: Any, *, source: str = "<memory>") -> dict[str, Any]:
        raise NotImplementedError
