"""Gemini adapter - one real HTTP call, clear errors, no faked replies."""

from __future__ import annotations

import base64
import mimetypes
import time
from pathlib import Path

import httpx

from ... import config
from .base import AdapterError, ModelAdapter

API_ROOT = "https://generativelanguage.googleapis.com/v1beta"

# Google-side overload ("high demand") is temporary - worth a short retry.
# 429 (daily quota) is NOT retried: it never clears in seconds.
TRANSIENT_STATUS = (502, 503, 504)


class GeminiAdapter(ModelAdapter):
    name = "gemini"

    def __init__(self, api_key: str | None = None, model: str | None = None,
                 timeout: float | None = None, transport: httpx.BaseTransport | None = None,
                 retries: int = 2, retry_backoff: float = 2.0):
        self.api_key = (config.GEMINI_API_KEY if api_key is None else (api_key or "")).strip()
        self.model = (config.GEMINI_MODEL if model is None else (model or "")).strip()
        self.timeout = config.GEMINI_TIMEOUT if timeout is None else float(timeout)
        self.retries = max(0, int(retries))
        self.retry_backoff = float(retry_backoff)
        self._transport = transport  # injected in tests, never in production

    def is_configured(self) -> bool:
        return bool(self.api_key and self.model)

    def answer(self, image_path: str, question: str) -> str:
        if not self.api_key:
            raise AdapterError(
                "GEMINI_API_KEY is not set. Copy .env.example to .env and add your key, "
                "or use Manual Evaluation."
            )
        if not self.model:
            raise AdapterError("GEMINI_MODEL is not set in .env.")

        path = Path(image_path)
        if not path.is_absolute():
            path = config.ROOT / path
        if not path.exists():
            raise AdapterError(f"Image not found: {path}")

        media_type = mimetypes.guess_type(str(path))[0] or "image/png"
        data = base64.b64encode(path.read_bytes()).decode("ascii")

        payload = {
            "contents": [{
                "parts": [
                    {"text": question},
                    {"inline_data": {"mime_type": media_type, "data": data}},
                ]
            }]
        }
        url = f"{API_ROOT}/models/{self.model}:generateContent"
        headers = {"x-goog-api-key": self.api_key}

        response = None
        for attempt in range(self.retries + 1):
            try:
                with httpx.Client(timeout=self.timeout, transport=self._transport) as client:
                    response = client.post(url, json=payload, headers=headers)
            except httpx.TimeoutException:
                raise AdapterError(f"Gemini request timed out after {self.timeout}s.")
            except httpx.HTTPError as exc:
                raise AdapterError(
                    f"Network error calling Gemini: {type(exc).__name__}: {exc}"
                )
            if response.status_code in TRANSIENT_STATUS and attempt < self.retries:
                if self.retry_backoff > 0:
                    time.sleep(self.retry_backoff * (attempt + 1))
                continue
            break

        if response.status_code == 429:
            raise AdapterError("Gemini rate limit reached (HTTP 429). Wait a moment and retry.")
        if response.status_code >= 400:
            raise AdapterError(
                f"Gemini API error HTTP {response.status_code}: {response.text[:300]}"
            )

        try:
            parts = response.json()["candidates"][0]["content"]["parts"]
        except (KeyError, IndexError, TypeError, ValueError):
            raise AdapterError(f"Unexpected Gemini response: {response.text[:300]}")

        text = "".join(
            p.get("text", "") for p in parts if isinstance(p, dict)
        ).strip()
        if not text:
            raise AdapterError("Gemini returned an empty answer.")
        return text
