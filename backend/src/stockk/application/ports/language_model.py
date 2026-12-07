from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol

MessageRole = Literal["system", "user", "assistant"]


@dataclass(frozen=True, slots=True)
class ModelMessage:
    role: MessageRole
    content: str


@dataclass(frozen=True, slots=True)
class ModelReply:
    text: str
    input_tokens: int
    output_tokens: int
    provider: str


class LanguageModel(Protocol):
    name: str

    async def complete(
        self,
        messages: tuple[ModelMessage, ...],
        max_output_tokens: int,
        want_json: bool,
    ) -> ModelReply: ...
