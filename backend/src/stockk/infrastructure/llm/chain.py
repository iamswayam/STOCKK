from __future__ import annotations

import time
from math import ceil

from stockk.application.errors import (
    LlmInputTooLargeError,
    LlmRateLimitedError,
    LlmTemporaryUnavailableError,
    LlmUnavailableError,
)
from stockk.application.ports.language_model import LanguageModel, ModelMessage, ModelReply
from stockk.infrastructure.llm.usage import LlmUsageStore

_MAX_ESTIMATED_INPUT_TOKENS = 6000
_DEFAULT_COOLDOWN_SECONDS = 60.0
_DAILY_SOFT_LIMIT_RATIO = 0.9


class LanguageModelChain:
    def __init__(
        self,
        providers: dict[str, LanguageModel],
        order: tuple[str, ...],
        daily_limits: dict[str, int],
        usage: LlmUsageStore,
        missing_keys: tuple[str, ...] = (),
    ) -> None:
        self._providers = providers
        self._order = tuple(dict.fromkeys(order))
        self._daily_limits = daily_limits
        self._usage = usage
        self._missing_keys = missing_keys
        self._cooldowns: dict[str, float] = {}

    @property
    def missing_keys(self) -> tuple[str, ...]:
        return self._missing_keys

    async def complete(
        self,
        messages: tuple[ModelMessage, ...],
        max_output_tokens: int,
        want_json: bool,
    ) -> ModelReply:
        estimated_tokens = ceil(sum(len(message.content) for message in messages) / 4)
        if estimated_tokens > _MAX_ESTIMATED_INPUT_TOKENS:
            raise LlmInputTooLargeError()

        usage_today = await self._usage.get_today()
        errors: list[Exception] = []
        now = time.monotonic()
        for name in self._order:
            provider = self._providers.get(name)
            if provider is None or self._cooldowns.get(name, 0) > now:
                continue
            limit = self._daily_limits[name]
            consumed = usage_today.get(name)
            used_requests = consumed.requests if consumed is not None else 0
            if used_requests >= limit * _DAILY_SOFT_LIMIT_RATIO:
                continue

            await self._usage.record_request(name)
            try:
                reply = await provider.complete(messages, max_output_tokens, want_json)
            except LlmRateLimitedError as exc:
                self._cooldowns[name] = time.monotonic() + (
                    exc.retry_after_seconds
                    if exc.retry_after_seconds is not None
                    else _DEFAULT_COOLDOWN_SECONDS
                )
                errors.append(exc)
            except LlmTemporaryUnavailableError as exc:
                self._cooldowns[name] = time.monotonic() + _DEFAULT_COOLDOWN_SECONDS
                errors.append(exc)
            except LlmUnavailableError as exc:
                errors.append(exc)
            else:
                await self._usage.record_tokens(name, reply.input_tokens, reply.output_tokens)
                return reply

        if not self._providers and self._missing_keys:
            raise LlmUnavailableError(self._missing_keys)
        raise LlmUnavailableError(self._missing_keys) from (errors[-1] if errors else None)
