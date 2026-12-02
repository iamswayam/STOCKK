from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol, TypeVar

from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.instrument import Instrument
from stockk.domain.market.price_bar import PriceBar
from stockk.domain.market.quote import Quote
from stockk.domain.validation import require_utc

T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class Sourced[T]:
    value: T
    source: SourceRef
    retrieved_at: datetime
    from_cache: bool

    def __post_init__(self) -> None:
        object.__setattr__(self, "retrieved_at", require_utc(self.retrieved_at, "retrieved_at"))


class MarketDataProvider(Protocol):
    name: str

    async def get_quote(self, instrument: Instrument) -> Sourced[Quote]: ...

    async def get_price_history(
        self, instrument: Instrument, start: date, end: date
    ) -> Sourced[tuple[PriceBar, ...]]: ...
