from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime

import structlog

from stockk.application.errors import ExternalServiceUnavailableError
from stockk.application.ports.market_data import Sourced
from stockk.domain.validation import require_utc

_logger = structlog.get_logger(__name__)


@dataclass(frozen=True, slots=True)
class CacheEntry[T]:
    sourced: Sourced[T]
    expires_at: datetime

    def is_fresh(self, now: datetime) -> bool:
        return self.expires_at > require_utc(now, "now")


def _utc_now() -> datetime:
    return datetime.now(UTC)


async def cache_aside[T](
    read: Callable[[], Awaitable[CacheEntry[T] | None]],
    fetch: Callable[[], Awaitable[Sourced[T]]],
    store: Callable[[Sourced[T], int], Awaitable[None]],
    *,
    ttl_seconds: int,
    clock: Callable[[], datetime] = _utc_now,
    kind: str,
    instrument_key: str,
) -> Sourced[T]:
    stale = await read()
    if stale is not None and stale.is_fresh(require_utc(clock(), "clock")):
        return replace(stale.sourced, from_cache=True)
    try:
        sourced = await fetch()
    except ExternalServiceUnavailableError:
        if stale is None:
            raise
        _logger.warning(
            "Serving stale market-data cache after provider failure",
            kind=kind,
            instrument_key=instrument_key,
        )
        return replace(stale.sourced, from_cache=True)
    await store(sourced, ttl_seconds)
    return sourced
