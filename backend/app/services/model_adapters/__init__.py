"""Adapter registry: model_name (as sent by the API) -> adapter instance."""

from __future__ import annotations

from .base import AdapterError, ModelAdapter
from .gemini import GeminiAdapter
from .mock import MockAdapter

ADAPTERS: dict[str, type[ModelAdapter]] = {
    "gemini": GeminiAdapter,
    "mock": MockAdapter,
}

AVAILABLE_MODELS = ["manual", *ADAPTERS.keys()]


def get_adapter(name: str) -> ModelAdapter:
    key = (name or "").strip().lower()
    if key not in ADAPTERS:
        raise KeyError(name)
    return ADAPTERS[key]()
