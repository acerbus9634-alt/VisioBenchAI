"""Model adapter contract."""

from __future__ import annotations


class AdapterError(Exception):
    """The model call failed. Adapters raise this instead of inventing a reply."""


class ModelAdapter:
    """answer(image_path, question) -> raw text from the model.

    On any failure the adapter raises AdapterError with a clear message.
    It never fakes a reply (blueprint section 7).
    """

    name: str = "base"

    def is_configured(self) -> bool:
        return True

    def answer(self, image_path: str, question: str) -> str:
        raise NotImplementedError
