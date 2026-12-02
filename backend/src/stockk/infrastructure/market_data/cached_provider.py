from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, date, datetime

import structlog

from stockk.application.errors import ExternalServiceUnavailableError
from stockk.application.ports.market_data import MarketDataProvider, Sourced
from stockk.domain.market.instrument import Instrument
from stockk.domain.market.price_bar import PriceBar
from stockk.domain.market.quote import Quote
from stockk.domain.validation import require_utc
from stockk.infrastructure.market_data.cache import SQLiteMarketDataCache

_logger = structlog.get_logger(__name__)


def _utc_now() -> datetime:
    return datetime.now(UTC)


class CachedMarketDataProvider(MarketDataProvider):
    def __init__(
        self,
        provider: MarketDataProvider,
        cache: SQLiteMarketDataCache,
        *,
        quote_ttl_seconds: int,
        history_ttl_seconds: int,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._provider = provider
        self._cache = cache
        self._quote_ttl = quote_ttl_seconds
        self._history_ttl = history_ttl_seconds
        self._clock = clock
        self.name = provider.name

    async def get_quote(self, instrument: Instrument) -> Sourced[Quote]:
        stale = await self._cache.get_quote(instrument)
        if stale is not None and stale.is_fresh(require_utc(self._clock(), "clock")):
            return replace(stale.sourced, from_cache=True)
        try:
            sourced = await self._provider.get_quote(instrument)
        except ExternalServiceUnavailableError:
            if stale is None:
                raise
            _logger.warning(
                "Serving stale market-data cache after provider failure",
                kind="quote",
                instrument_key=instrument.key,
            )
            return replace(stale.sourced, from_cache=True)
        await self._cache.store_quote(sourced, self._quote_ttl)
        return sourced

    async def get_price_history(
        self, instrument: Instrument, start: date, end: date
    ) -> Sourced[tuple[PriceBar, ...]]:
        stale = await self._cache.get_history(instrument, start, end)
        if stale is not None and stale.is_fresh(require_utc(self._clock(), "clock")):
            return replace(stale.sourced, from_cache=True)
        try:
            sourced = await self._provider.get_price_history(instrument, start, end)
        except ExternalServiceUnavailableError:
            if stale is None:
                raise
            _logger.warning(
                "Serving stale market-data cache after provider failure",
                kind="history",
                instrument_key=instrument.key,
            )
            return replace(stale.sourced, from_cache=True)
        await self._cache.store_history(
            instrument,
            start,
            end,
            sourced,
            self._history_ttl,
        )
        return sourced
