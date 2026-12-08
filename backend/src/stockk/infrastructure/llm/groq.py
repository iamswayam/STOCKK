from __future__ import annotations

import asyncio
import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import httpx
import structlog

from stockk.application.errors import (
    LlmRateLimitedError,
    LlmTemporaryUnavailableError,
    LlmUnavailableError,
)
from stockk.application.ports.language_model import LanguageModel, ModelMessage, ModelReply

_API_URL = "https://api.groq.com/openai/v1/chat/completions"
_TIMEOUT_SECONDS = 20
_logger = structlog.get_logger(__name__)


class GroqLanguageModel(LanguageModel):
    name = "groq"

    def __init__(
        self,
        api_key: str,
        model: str,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._transport = transport

    async def complete(
        self,
        messages: tuple[ModelMessage, ...],
        max_output_tokens: int,
        want_json: bool,
    ) -> ModelReply:
        body: dict[str, object] = {
            "model": self._model,
            "messages": [
                {"role": message.role, "content": message.content} for message in messages
            ],
            "max_completion_tokens": max_output_tokens,
        }
        if want_json:
            body["response_format"] = {"type": "json_object"}
        started = time.monotonic()
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(_TIMEOUT_SECONDS),
                transport=self._transport,
            ) as client:
                async with asyncio.timeout(_TIMEOUT_SECONDS):
                    response = await client.post(
                        _API_URL,
                        headers={
                            "Authorization": f"Bearer {self._api_key}",
                            "Content-Type": "application/json",
                        },
                        json=body,
                    )
        except (httpx.HTTPError, TimeoutError) as exc:
            _logger.warning(
                "Language model request failed",
                provider=self.name,
                latency_ms=round((time.monotonic() - started) * 1000, 2),
            )
            raise LlmTemporaryUnavailableError() from exc

        latency_ms = round((time.monotonic() - started) * 1000, 2)
        if response.status_code == 429:
            _logger.warning(
                "Language model rate limited",
                provider=self.name,
                latency_ms=latency_ms,
            )
            raise LlmRateLimitedError(_retry_after_seconds(response.headers))
        if response.status_code >= 500:
            _logger.warning(
                "Language model request failed",
                provider=self.name,
                status_code=response.status_code,
                latency_ms=latency_ms,
            )
            raise LlmTemporaryUnavailableError()
        if response.is_error:
            _logger.warning(
                "Language model request failed",
                provider=self.name,
                status_code=response.status_code,
                latency_ms=latency_ms,
            )
            raise LlmUnavailableError()

        try:
            payload = response.json()
            text = payload["choices"][0]["message"]["content"]
            usage = payload.get("usage", {})
            input_tokens = _token_count(usage.get("prompt_tokens"))
            output_tokens = _token_count(usage.get("completion_tokens"))
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise LlmUnavailableError() from exc
        if not isinstance(text, str) or not text:
            raise LlmUnavailableError()
        _logger.info(
            "Language model request completed",
            provider=self.name,
            latency_ms=latency_ms,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )
        return ModelReply(text, input_tokens, output_tokens, self.name)


def _token_count(value: object) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def _retry_after_seconds(headers: httpx.Headers) -> float | None:
    value = headers.get("Retry-After")
    if value is None:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        try:
            retry_at = parsedate_to_datetime(value)
        except (TypeError, ValueError, OverflowError):
            return None
        if retry_at.tzinfo is None:
            retry_at = retry_at.replace(tzinfo=UTC)
        return max(0.0, (retry_at.astimezone(UTC) - datetime.now(UTC)).total_seconds())
