from __future__ import annotations

import asyncio
import random
from collections.abc import Awaitable, Callable
from datetime import UTC, date, datetime, timedelta
from typing import Protocol, TypeVar

import structlog

from stockk.application.errors import ExternalServiceUnavailableError, ProviderRateLimitedError
from stockk.application.ports.fundamentals import FundamentalsProvider
from stockk.application.ports.market_data import MarketDataProvider, Sourced
from stockk.domain.market.fundamentals import FundamentalsSnapshot
from stockk.domain.market.instrument import Instrument
from stockk.domain.market.price_bar import PriceBar
from stockk.domain.market.quote import Quote
from stockk.domain.validation import require_utc

T = TypeVar("T")
_logger = structlog.get_logger(__name__)


class _YahooProvider(MarketDataProvider, FundamentalsProvider, Protocol): ...


def _utc_now() -> datetime:
    return datetime.now(UTC)


async def _async_sleep(seconds: float) -> None:
    await asyncio.sleep(seconds)


class ThrottledMarketDataProvider(MarketDataProvider):
    def __init__(
        self,
        provider: _YahooProvider,
        *,
        min_interval_seconds: float,
        max_retries: int,
        cooldown_seconds: float,
        clock: Callable[[], datetime] = _utc_now,
        sleep: Callable[[float], Awaitable[None]] = _async_sleep,
        jitter: Callable[[], float] = random.random,
    ) -> None:
        self._provider = provider
        self.name = provider.name
        self._min_interval = min_interval_seconds
        self._max_retries = max_retries
        self._cooldown_seconds = cooldown_seconds
        self._clock = clock
        self._sleep = sleep
        self._jitter = jitter
        self._semaphore = asyncio.Semaphore(1)
        self._state_lock = asyncio.Lock()
        self._last_started: datetime | None = None
        self._cooldown_until: datetime | None = None

    async def get_quote(self, instrument: Instrument) -> Sourced[Quote]:
        return await self._execute(lambda: self._provider.get_quote(instrument))

    async def get_price_history(
        self, instrument: Instrument, start: date, end: date
    ) -> Sourced[tuple[PriceBar, ...]]:
        return await self._execute(lambda: self._provider.get_price_history(instrument, start, end))

    async def get_fundamentals(self, instrument: Instrument) -> Sourced[FundamentalsSnapshot]:
        return await self._execute(lambda: self._provider.get_fundamentals(instrument))

    async def _execute(self, operation: Callable[[], Awaitable[T]]) -> T:
        async with self._semaphore:
            for attempt in range(self._max_retries + 1):
                await self._wait_for_turn(check_cooldown=attempt == 0)
                try:
                    return await operation()
                except ProviderRateLimitedError:
                    await self._open_cooldown()
                    if attempt >= self._max_retries:
                        raise
                    _logger.warning(
                        "Market-data provider rate limited request",
                        retry=attempt + 1,
                    )
                except ExternalServiceUnavailableError:
                    if attempt >= self._max_retries:
                        raise
                delay = 0.5 * (2**attempt) + self._jitter() * 0.5
                await self._sleep(delay)
        raise ExternalServiceUnavailableError()

    async def _wait_for_turn(self, *, check_cooldown: bool) -> None:
        while True:
            async with self._state_lock:
                now = require_utc(self._clock(), "clock")
                if check_cooldown and self._cooldown_until is not None:
                    if now < self._cooldown_until:
                        raise ProviderRateLimitedError()
                    self._cooldown_until = None
                if self._last_started is None:
                    self._last_started = now
                    return
                next_allowed = self._last_started + timedelta(seconds=self._min_interval)
                delay = (next_allowed - now).total_seconds()
                if delay <= 0:
                    self._last_started = now
                    return
            await self._sleep(delay)

    async def _open_cooldown(self) -> None:
        async with self._state_lock:
            self._cooldown_until = require_utc(self._clock(), "clock") + timedelta(
                seconds=self._cooldown_seconds
            )
