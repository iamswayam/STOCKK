from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from stockk.application.ports.market_data import MarketDataProvider, Sourced
from stockk.domain.errors import InvalidValueError
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.instrument import Instrument
from stockk.domain.market.price_bar import PriceBar

MAX_HISTORY_YEARS = 5


@dataclass(frozen=True, slots=True)
class PriceHistoryResult:
    bars: tuple[PriceBar, ...]
    source: SourceRef
    from_cache: bool
    retrieved_at: datetime


def _earliest_allowed_date(end: date) -> date:
    if end.year <= MAX_HISTORY_YEARS:
        return date.min
    try:
        return end.replace(year=end.year - MAX_HISTORY_YEARS)
    except ValueError:
        return end.replace(year=end.year - MAX_HISTORY_YEARS, day=28)


class GetPriceHistory:
    def __init__(self, provider: MarketDataProvider) -> None:
        self._provider = provider

    async def __call__(self, instrument: Instrument, start: date, end: date) -> PriceHistoryResult:
        if start > end:
            raise InvalidValueError("start must be on or before end.")
        if start < _earliest_allowed_date(end):
            raise InvalidValueError("price history cannot span more than five years.")
        sourced: Sourced[tuple[PriceBar, ...]] = await self._provider.get_price_history(
            instrument, start, end
        )
        return PriceHistoryResult(
            bars=sourced.value,
            source=sourced.source,
            from_cache=sourced.from_cache,
            retrieved_at=sourced.retrieved_at,
        )
