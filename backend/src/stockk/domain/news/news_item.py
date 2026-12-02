from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from stockk.domain.errors import InvalidValueError
from stockk.domain.market.instrument import Instrument
from stockk.domain.validation import require_non_empty, require_utc


@dataclass(frozen=True, slots=True)
class NewsItem:
    title: str
    url: str
    publisher: str
    published_at: datetime
    instrument: Instrument | None = None

    def __post_init__(self) -> None:
        require_non_empty(self.title, "title")
        require_non_empty(self.url, "url")
        if not isinstance(self.url, str) or not self.url.startswith(("http://", "https://")):
            raise InvalidValueError("url must start with http:// or https://.")
        require_non_empty(self.publisher, "publisher")
        object.__setattr__(self, "published_at", require_utc(self.published_at, "published_at"))
        if self.instrument is not None and not isinstance(self.instrument, Instrument):
            raise InvalidValueError("instrument must be an Instrument or None.")
