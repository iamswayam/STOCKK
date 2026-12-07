import json

import httpx
import pytest

from stockk.application.errors import LlmRateLimitedError, LlmUnavailableError
from stockk.application.ports.language_model import ModelMessage
from stockk.infrastructure.llm.gemini import GeminiLanguageModel
from stockk.infrastructure.llm.groq import GroqLanguageModel


@pytest.mark.anyio
async def test_gemini_adapter_uses_documented_rest_shape() -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/models/test-model:generateContent")
        assert request.headers["x-goog-api-key"] == "test-key"
        payload = json.loads(request.content)
        assert payload["systemInstruction"]["parts"][0]["text"] == "Rules"
        assert payload["contents"][0]["role"] == "user"
        assert payload["generationConfig"] == {
            "maxOutputTokens": 12,
            "responseMimeType": "application/json",
        }
        return httpx.Response(
            200,
            json={
                "candidates": [{"content": {"parts": [{"text": '{"ok":true}'}]}}],
                "usageMetadata": {"promptTokenCount": 4, "candidatesTokenCount": 2},
            },
        )

    model = GeminiLanguageModel(
        "test-key",
        "test-model",
        transport=httpx.MockTransport(respond),
    )
    reply = await model.complete(
        (ModelMessage("system", "Rules"), ModelMessage("user", "Question")),
        12,
        True,
    )

    assert reply.text == '{"ok":true}'
    assert reply.provider == "gemini"
    assert reply.input_tokens == 4
    assert reply.output_tokens == 2


@pytest.mark.anyio
async def test_groq_adapter_uses_documented_json_completion_shape() -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/openai/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer test-key"
        payload = json.loads(request.content)
        assert payload["model"] == "test-model"
        assert payload["messages"] == [{"role": "user", "content": "Question"}]
        assert payload["max_completion_tokens"] == 10
        assert payload["response_format"] == {"type": "json_object"}
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": '{"ok":true}'}}],
                "usage": {"prompt_tokens": 5, "completion_tokens": 3},
            },
        )

    model = GroqLanguageModel(
        "test-key",
        "test-model",
        transport=httpx.MockTransport(respond),
    )
    reply = await model.complete((ModelMessage("user", "Question"),), 10, True)

    assert reply.text == '{"ok":true}'
    assert reply.provider == "groq"
    assert reply.input_tokens == 5
    assert reply.output_tokens == 3


@pytest.mark.anyio
async def test_provider_maps_rate_limit_and_retry_after() -> None:
    model = GeminiLanguageModel(
        "test-key",
        "test-model",
        transport=httpx.MockTransport(
            lambda _request: httpx.Response(429, headers={"Retry-After": "17"})
        ),
    )

    with pytest.raises(LlmRateLimitedError) as error:
        await model.complete((ModelMessage("user", "Question"),), 10, True)

    assert error.value.retry_after_seconds == 17


@pytest.mark.anyio
async def test_provider_maps_server_failure_to_unavailable() -> None:
    model = GroqLanguageModel(
        "test-key",
        "test-model",
        transport=httpx.MockTransport(lambda _request: httpx.Response(503)),
    )

    with pytest.raises(LlmUnavailableError):
        await model.complete((ModelMessage("user", "Question"),), 10, True)


@pytest.mark.anyio
async def test_live_model_hosts_are_blocked_by_test_guard() -> None:
    models = (
        GeminiLanguageModel("test-key", "test-model"),
        GroqLanguageModel("test-key", "test-model"),
    )

    for model in models:
        with pytest.raises(RuntimeError, match="real model calls are forbidden in tests"):
            await model.complete((ModelMessage("user", "Question"),), 10, True)
