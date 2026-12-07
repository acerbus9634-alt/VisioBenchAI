"""Gemini adapter: mocked responses only, clearly labelled as mocked.

No test here ever reaches the network: transport is injected, or the call
fails before sending anything.
"""

import json

import httpx
import pytest
from PIL import Image

from app.services.model_adapters import AVAILABLE_MODELS, get_adapter
from app.services.model_adapters.base import AdapterError
from app.services.model_adapters.gemini import GeminiAdapter
from app.services.model_adapters.mock import MockAdapter


def _png(tmp_path):
    path = tmp_path / "tiny.png"
    Image.new("RGB", (8, 8), (255, 0, 0)).save(path)
    return str(path)


def _ok_payload(text="42"):
    return {"candidates": [{"content": {"parts": [{"text": text}]}}]}


def test_registry_exposes_manual_gemini_mock():
    assert "manual" in AVAILABLE_MODELS
    assert "gemini" in AVAILABLE_MODELS
    assert "mock" in AVAILABLE_MODELS
    assert isinstance(get_adapter("gemini"), GeminiAdapter)
    assert isinstance(get_adapter("MOCK"), MockAdapter)  # case-insensitive
    with pytest.raises(KeyError):
        get_adapter("hal-9000")


def test_mock_reply_is_labelled_as_mocked():
    reply = MockAdapter().answer("/anywhere.png", "any question")
    assert reply.startswith("[MOCKED RESPONSE]")


def test_gemini_without_key_is_not_configured_and_never_fakes(tmp_path):
    adapter = GeminiAdapter(api_key="", model="gemini-2.5-flash")
    assert adapter.is_configured() is False
    with pytest.raises(AdapterError) as exc:
        adapter.answer(_png(tmp_path), "question")
    assert "GEMINI_API_KEY" in str(exc.value)


def test_gemini_success_parses_text(tmp_path):
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["request"] = request
        return httpx.Response(200, json=_ok_payload("Plums"))

    adapter = GeminiAdapter(api_key="fake-key", model="gemini-2.5-flash",
                            transport=httpx.MockTransport(handler))
    assert adapter.is_configured() is True
    reply = adapter.answer(_png(tmp_path), "Which bar is tallest?")
    assert reply == "Plums"
    # The request really carried the key and the image.
    req = captured["request"]
    assert req.headers["x-goog-api-key"] == "fake-key"
    body = json.loads(req.content)
    data = body["contents"][0]["parts"][1]["inline_data"]["data"]
    assert len(data) > 0  # base64 image present


def test_gemini_rate_limit_message(tmp_path):
    def handler(request):
        return httpx.Response(429, text="quota")

    adapter = GeminiAdapter(api_key="k", model="m",
                            transport=httpx.MockTransport(handler))
    with pytest.raises(AdapterError) as exc:
        adapter.answer(_png(tmp_path), "q")
    assert "429" in str(exc.value) and "rate limit" in str(exc.value).lower()


def test_gemini_retries_transient_503_then_succeeds(tmp_path):
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        if calls["n"] < 3:
            return httpx.Response(503, text="high demand")
        return httpx.Response(200, json=_ok_payload("61"))

    adapter = GeminiAdapter(api_key="k", model="m",
                            transport=httpx.MockTransport(handler),
                            retry_backoff=0)
    assert adapter.answer(_png(tmp_path), "q") == "61"
    assert calls["n"] == 3  # two retries, then success


def test_gemini_503_gives_up_with_clear_error(tmp_path):
    def handler(request):
        return httpx.Response(503, text="still overloaded")

    adapter = GeminiAdapter(api_key="k", model="m",
                            transport=httpx.MockTransport(handler),
                            retries=1, retry_backoff=0)
    with pytest.raises(AdapterError) as exc:
        adapter.answer(_png(tmp_path), "q")
    assert "503" in str(exc.value)


def test_gemini_rate_limit_is_not_retried(tmp_path):
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        return httpx.Response(429, text="quota")

    adapter = GeminiAdapter(api_key="k", model="m",
                            transport=httpx.MockTransport(handler),
                            retry_backoff=0)
    with pytest.raises(AdapterError):
        adapter.answer(_png(tmp_path), "q")
    assert calls["n"] == 1  # daily quota: retrying is pointless


def test_gemini_http_error_message(tmp_path):
    def handler(request):
        return httpx.Response(400, text="bad request body")

    adapter = GeminiAdapter(api_key="k", model="m",
                            transport=httpx.MockTransport(handler))
    with pytest.raises(AdapterError) as exc:
        adapter.answer(_png(tmp_path), "q")
    assert "400" in str(exc.value)


def test_gemini_network_error_is_reported_not_faked(tmp_path):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    adapter = GeminiAdapter(api_key="k", model="m",
                            transport=httpx.MockTransport(handler))
    with pytest.raises(AdapterError) as exc:
        adapter.answer(_png(tmp_path), "q")
    assert "Network error" in str(exc.value)


def test_gemini_unexpected_shape_is_an_error(tmp_path):
    def handler(request):
        return httpx.Response(200, json={"nope": True})

    adapter = GeminiAdapter(api_key="k", model="m",
                            transport=httpx.MockTransport(handler))
    with pytest.raises(AdapterError) as exc:
        adapter.answer(_png(tmp_path), "q")
    assert "Unexpected Gemini response" in str(exc.value)


def test_gemini_empty_answer_is_an_error(tmp_path):
    def handler(request):
        return httpx.Response(200, json=_ok_payload(""))

    adapter = GeminiAdapter(api_key="k", model="m",
                            transport=httpx.MockTransport(handler))
    with pytest.raises(AdapterError) as exc:
        adapter.answer(_png(tmp_path), "q")
    assert "empty" in str(exc.value).lower()


def test_missing_image_is_an_error(tmp_path):
    adapter = GeminiAdapter(api_key="k", model="m")
    with pytest.raises(AdapterError) as exc:
        adapter.answer(str(tmp_path / "does-not-exist.png"), "q")
    assert "not found" in str(exc.value).lower()
