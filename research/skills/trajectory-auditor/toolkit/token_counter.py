"""Pluggable token counting; character approximation is only a fallback."""
from __future__ import annotations

def build_token_counter(name: str = "char_approx", model: str | None = None):
    if name == "char_approx":
        return lambda text: max(1, (len(text) + 3) // 4)
    if name == "tiktoken":
        try: import tiktoken
        except ImportError as exc: raise RuntimeError("Install tiktoken to use this tokenizer") from exc
        encoding = tiktoken.encoding_for_model(model or "gpt-4o")
        return lambda text: len(encoding.encode(text))
    raise ValueError(f"Unknown tokenizer {name!r}")
