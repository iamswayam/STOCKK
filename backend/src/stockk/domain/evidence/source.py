from __future__ import annotations

import re
from dataclasses import dataclass

from stockk.domain.errors import InvalidValueError

_PROVIDER_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


@dataclass(frozen=True, slots=True)
class SourceRef:
    provider: str
    url: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.provider, str) or _PROVIDER_PATTERN.fullmatch(self.provider) is None:
            raise InvalidValueError("provider must be a non-empty lowercase slug.")
        if self.url is not None and (
            not isinstance(self.url, str) or not self.url.startswith(("http://", "https://"))
        ):
            raise InvalidValueError("source url must start with http:// or https://.")
