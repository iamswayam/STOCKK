from __future__ import annotations

import asyncio
import json
import sqlite3
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import TypeVar, cast

import structlog

from stockk.application.ports.market_data import Sourced
from stockk.domain.errors import InvalidValueError
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.fundamentals import FundamentalsSnapshot
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.domain.market.price_bar import PriceBar
from stockk.domain.market.quote import Quote
from stockk.domain.news.news_item import NewsItem
from stockk.domain.validation import require_utc
from stockk.infrastructure.caching.cache_aside import CacheEntry

T = TypeVar("T")
_logger = structlog.get_logger(__name__)


class SQLiteMarketDataCache:
    def __init__(self, path: Path) -> None:
        self._path = path

    async def get_quote(self, instrument: Instrument) -> CacheEntry[Quote] | None:
        return await asyncio.to_thread(
            self._read,
            "quote",
            instrument.key,
            "",
            self._decode_quote,
        )

    async def store_quote(self, sourced: Sourced[Quote], ttl_seconds: int) -> None:
        await asyncio.to_thread(
            self._store,
            "quote",
            sourced.value.instrument.key,
            "",
            self._encode_quote(sourced.value),
            sourced,
            ttl_seconds,
        )

    async def get_history(
        self, instrument: Instrument, start: date, end: date
    ) -> CacheEntry[tuple[PriceBar, ...]] | None:
        params = f"{start.isoformat()}:{end.isoformat()}"
        return await asyncio.to_thread(
            self._read,
            "history",
            instrument.key,
            params,
            self._decode_history,
        )

    async def store_history(
        self,
        instrument: Instrument,
        start: date,
        end: date,
        sourced: Sourced[tuple[PriceBar, ...]],
        ttl_seconds: int,
    ) -> None:
        params = f"{start.isoformat()}:{end.isoformat()}"
        await asyncio.to_thread(
            self._store,
            "history",
            instrument.key,
            params,
            self._encode_history(instrument, sourced.value),
            sourced,
            ttl_seconds,
        )

    async def get_fundamentals(
        self, instrument: Instrument
    ) -> CacheEntry[FundamentalsSnapshot] | None:
        return await asyncio.to_thread(
            self._read,
            "fundamentals",
            instrument.key,
            "",
            self._decode_fundamentals,
        )

    async def store_fundamentals(
        self, sourced: Sourced[FundamentalsSnapshot], ttl_seconds: int
    ) -> None:
        await asyncio.to_thread(
            self._store,
            "fundamentals",
            sourced.value.instrument.key,
            "",
            self._encode_fundamentals(sourced.value),
            sourced,
            ttl_seconds,
        )

    async def get_news(
        self, instrument: Instrument | None, limit: int
    ) -> CacheEntry[tuple[NewsItem, ...]] | None:
        instrument_key = instrument.key if instrument is not None else "MARKET"
        return await asyncio.to_thread(
            self._read,
            "news",
            instrument_key,
            str(limit),
            self._decode_news,
        )

    async def store_news(
        self,
        instrument: Instrument | None,
        limit: int,
        sourced: Sourced[tuple[NewsItem, ...]],
        ttl_seconds: int,
    ) -> None:
        instrument_key = instrument.key if instrument is not None else "MARKET"
        await asyncio.to_thread(
            self._store,
            "news",
            instrument_key,
            str(limit),
            self._encode_news(sourced.value),
            sourced,
            ttl_seconds,
        )

    async def check_ready(self) -> None:
        await asyncio.to_thread(self._check_ready)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self._path, timeout=5)
        try:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA busy_timeout=5000")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS market_data_cache (
                    kind TEXT NOT NULL,
                    instrument_key TEXT NOT NULL,
                    params TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    source_url TEXT,
                    retrieved_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    PRIMARY KEY (kind, instrument_key, params)
                )
                """
            )
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _read(
        self,
        kind: str,
        instrument_key: str,
        params: str,
        decoder: Callable[[object], T],
    ) -> CacheEntry[T] | None:
        try:
            with self._connect() as connection:
                row = connection.execute(
                    """
                    SELECT payload, provider, source_url, retrieved_at, expires_at
                    FROM market_data_cache
                    WHERE kind = ? AND instrument_key = ? AND params = ?
                    """,
                    (kind, instrument_key, params),
                ).fetchone()
                if row is None:
                    return None
                try:
                    payload = json.loads(row[0])
                    sourced = Sourced(
                        value=decoder(payload),
                        source=SourceRef(provider=row[1], url=row[2]),
                        retrieved_at=datetime.fromisoformat(row[3]),
                        from_cache=True,
                    )
                    expires_at = require_utc(datetime.fromisoformat(row[4]), "expires_at")
                    return CacheEntry(sourced=sourced, expires_at=expires_at)
                except (
                    InvalidValueError,
                    json.JSONDecodeError,
                    KeyError,
                    TypeError,
                    ValueError,
                    OverflowError,
                ) as exc:
                    _logger.warning(
                        "Discarding corrupt market-data cache entry",
                        kind=kind,
                        instrument_key=instrument_key,
                        error_type=type(exc).__name__,
                    )
                    connection.execute(
                        """
                        DELETE FROM market_data_cache
                        WHERE kind = ? AND instrument_key = ? AND params = ?
                        """,
                        (kind, instrument_key, params),
                    )
                    return None
        except (OSError, sqlite3.Error) as exc:
            _logger.warning(
                "Market-data cache read failed",
                kind=kind,
                instrument_key=instrument_key,
                error_type=type(exc).__name__,
            )
            return None

    def _store(
        self,
        kind: str,
        instrument_key: str,
        params: str,
        payload: object,
        sourced: Sourced[T],
        ttl_seconds: int,
    ) -> None:
        expires_at = sourced.retrieved_at + timedelta(seconds=ttl_seconds)
        try:
            with self._connect() as connection:
                connection.execute(
                    """
                    INSERT INTO market_data_cache (
                        kind, instrument_key, params, payload, provider,
                        source_url, retrieved_at, expires_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(kind, instrument_key, params) DO UPDATE SET
                        payload = excluded.payload,
                        provider = excluded.provider,
                        source_url = excluded.source_url,
                        retrieved_at = excluded.retrieved_at,
                        expires_at = excluded.expires_at
                    """,
                    (
                        kind,
                        instrument_key,
                        params,
                        json.dumps(payload, separators=(",", ":"), allow_nan=False),
                        sourced.source.provider,
                        sourced.source.url,
                        sourced.retrieved_at.isoformat(),
                        expires_at.isoformat(),
                    ),
                )
        except (OSError, sqlite3.Error, TypeError, ValueError) as exc:
            _logger.warning(
                "Market-data cache write failed",
                kind=kind,
                instrument_key=instrument_key,
                error_type=type(exc).__name__,
            )

    def _check_ready(self) -> None:
        probe_key = f"probe:{uuid.uuid4().hex}"
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO market_data_cache (
                    kind, instrument_key, params, payload, provider,
                    source_url, retrieved_at, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "readiness",
                    probe_key,
                    "",
                    "{}",
                    "stockk",
                    None,
                    datetime.now(UTC).isoformat(),
                    datetime.now(UTC).isoformat(),
                ),
            )
            row = connection.execute(
                """
                SELECT payload FROM market_data_cache
                WHERE kind = ? AND instrument_key = ? AND params = ?
                """,
                ("readiness", probe_key, ""),
            ).fetchone()
            if row is None or row[0] != "{}":
                raise sqlite3.DatabaseError("cache readiness round trip failed")
            connection.execute(
                """
                DELETE FROM market_data_cache
                WHERE kind = ? AND instrument_key = ? AND params = ?
                """,
                ("readiness", probe_key, ""),
            )

    @staticmethod
    def _encode_quote(quote: Quote) -> dict[str, object]:
        return {
            "instrument": _encode_instrument(quote.instrument),
            "price": str(quote.price),
            "previous_close": str(quote.previous_close),
            "volume": quote.volume,
            "as_of": quote.as_of.isoformat(),
        }

    @staticmethod
    def _decode_quote(payload: object) -> Quote:
        data = _mapping(payload)
        return Quote(
            instrument=_decode_instrument(data["instrument"]),
            price=_decimal(data["price"]),
            previous_close=_decimal(data["previous_close"]),
            volume=_integer(data["volume"]),
            as_of=datetime.fromisoformat(_string(data["as_of"])),
        )

    @staticmethod
    def _encode_history(instrument: Instrument, bars: tuple[PriceBar, ...]) -> dict[str, object]:
        return {
            "instrument": _encode_instrument(instrument),
            "bars": [
                {
                    "trading_date": bar.trading_date.isoformat(),
                    "open": str(bar.open),
                    "high": str(bar.high),
                    "low": str(bar.low),
                    "close": str(bar.close),
                    "volume": bar.volume,
                }
                for bar in bars
            ],
        }

    @staticmethod
    def _decode_history(payload: object) -> tuple[PriceBar, ...]:
        outer = _mapping(payload)
        raw_bars = outer.get("bars")
        if not isinstance(raw_bars, list) or not raw_bars:
            raise ValueError("history cache payload must not be empty")
        data = cast(list[object], raw_bars)
        instrument = _decode_instrument(outer.get("instrument"))
        bars: list[PriceBar] = []
        for item in data:
            row = _mapping(item)
            bars.append(
                PriceBar(
                    instrument=instrument,
                    trading_date=date.fromisoformat(_string(row["trading_date"])),
                    open=_decimal(row["open"]),
                    high=_decimal(row["high"]),
                    low=_decimal(row["low"]),
                    close=_decimal(row["close"]),
                    volume=_integer(row["volume"]),
                )
            )
        return tuple(bars)

    @staticmethod
    def _encode_fundamentals(snapshot: FundamentalsSnapshot) -> dict[str, object]:
        fields = (
            "market_cap",
            "pe_ratio",
            "pb_ratio",
            "eps",
            "dividend_yield",
            "roe",
            "debt_to_equity",
            "revenue",
            "net_income",
        )
        return {
            "instrument": _encode_instrument(snapshot.instrument),
            "as_of": snapshot.as_of.isoformat(),
            "period_end": snapshot.period_end.isoformat() if snapshot.period_end else None,
            **{
                field: str(value) if (value := getattr(snapshot, field)) is not None else None
                for field in fields
            },
        }

    @staticmethod
    def _decode_fundamentals(payload: object) -> FundamentalsSnapshot:
        data = _mapping(payload)
        period_end_value = data.get("period_end")
        return FundamentalsSnapshot(
            instrument=_decode_instrument(data.get("instrument")),
            as_of=datetime.fromisoformat(_string(data["as_of"])),
            period_end=(
                date.fromisoformat(_string(period_end_value))
                if period_end_value is not None
                else None
            ),
            market_cap=_optional_decimal(data.get("market_cap")),
            pe_ratio=_optional_decimal(data.get("pe_ratio")),
            pb_ratio=_optional_decimal(data.get("pb_ratio")),
            eps=_optional_decimal(data.get("eps")),
            dividend_yield=_optional_decimal(data.get("dividend_yield")),
            roe=_optional_decimal(data.get("roe")),
            debt_to_equity=_optional_decimal(data.get("debt_to_equity")),
            revenue=_optional_decimal(data.get("revenue")),
            net_income=_optional_decimal(data.get("net_income")),
        )

    @staticmethod
    def _encode_news(items: tuple[NewsItem, ...]) -> list[dict[str, object]]:
        return [
            {
                "title": item.title,
                "url": item.url,
                "publisher": item.publisher,
                "published_at": item.published_at.isoformat(),
                "instrument": (
                    _encode_instrument(item.instrument) if item.instrument is not None else None
                ),
            }
            for item in items
        ]

    @staticmethod
    def _decode_news(payload: object) -> tuple[NewsItem, ...]:
        if not isinstance(payload, list):
            raise TypeError("news cache payload must be a list")
        items: list[NewsItem] = []
        for item in cast(list[object], payload):
            row = _mapping(item)
            raw_instrument = row.get("instrument")
            items.append(
                NewsItem(
                    title=_string(row["title"]),
                    url=_string(row["url"]),
                    publisher=_string(row["publisher"]),
                    published_at=datetime.fromisoformat(_string(row["published_at"])),
                    instrument=(
                        _decode_instrument(raw_instrument) if raw_instrument is not None else None
                    ),
                )
            )
        return tuple(items)


@dataclass(frozen=True, slots=True)
class MarketDataCacheReadinessProbe:
    cache: SQLiteMarketDataCache
    name: str = "market_data_cache"

    async def check(self) -> None:
        await self.cache.check_ready()


def _encode_instrument(instrument: Instrument) -> dict[str, str | None]:
    return {
        "symbol": instrument.symbol,
        "exchange": instrument.exchange.value,
        "name": instrument.name,
        "isin": instrument.isin,
        "sector": instrument.sector,
    }


def _decode_instrument(payload: object) -> Instrument:
    data = _mapping(payload)
    return Instrument(
        symbol=_string(data["symbol"]),
        exchange=Exchange(_string(data["exchange"])),
        name=_optional_string(data.get("name")),
        isin=_optional_string(data.get("isin")),
        sector=_optional_string(data.get("sector")),
    )


def _mapping(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise TypeError("cache payload object expected")
    return cast(dict[str, object], value)


def _string(value: object) -> str:
    if not isinstance(value, str):
        raise TypeError("cache string value expected")
    return value


def _optional_string(value: object) -> str | None:
    if value is not None and not isinstance(value, str):
        raise TypeError("cache optional string value expected")
    return value


def _decimal(value: object) -> Decimal:
    if not isinstance(value, str):
        raise TypeError("cache Decimal value expected")
    try:
        return Decimal(value)
    except InvalidOperation as exc:
        raise ValueError("cache Decimal value expected") from exc


def _optional_decimal(value: object) -> Decimal | None:
    if value is None:
        return None
    return _decimal(value)


def _integer(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("cache integer value expected")
    return value
