"""Small registry for built-in and user-defined trajectory adapters."""
from __future__ import annotations
from typing import Any

_ADAPTERS: dict[str, Any] = {}

def register_adapter(name: str, adapter: Any, *, replace: bool = False) -> None:
    if not name or not isinstance(name, str):
        raise ValueError("Adapter name must be a non-empty string")
    if name in _ADAPTERS and not replace:
        raise ValueError(f"Adapter already registered: {name}")
    if not callable(getattr(adapter, "can_handle", None)) or not callable(getattr(adapter, "normalize", None)):
        raise TypeError("Adapter must implement can_handle(data) and normalize(data, source=...)")
    _ADAPTERS[name] = adapter

def list_adapters() -> list[str]:
    return sorted(_ADAPTERS)

def get_adapter(name: str = "auto", data: Any = None) -> Any:
    if name != "auto":
        if name not in _ADAPTERS:
            raise KeyError(f"Unknown adapter {name!r}. Available: {', '.join(list_adapters())}")
        return _ADAPTERS[name]
    for adapter in _ADAPTERS.values():
        if adapter.can_handle(data):
            return adapter
    raise ValueError("No adapter recognizes this trajectory. Register a custom adapter or specify one explicitly.")
