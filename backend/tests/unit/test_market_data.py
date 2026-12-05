from __future__ import annotations

import asyncio
import json
import math
import sqlite3
from datetime import UTC, date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest
import yfinance as yf

from stockk.application.errors import (
    ExternalServiceUnavailableError,
    NotFoundError,
    ProviderRateLimitedError,
)
from stockk.application.ports.market_data import Sourced
from stockk.application.use_cases.get_price_history import GetPriceHistory
from stockk.application.use_cases.get_quote import GetQuote
from stockk.domain.errors import InvalidValueError
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.fundamentals import FundamentalsSnapshot
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.domain.market.price_bar import PriceBar
from stockk.domain.market.quote import Quote
from stockk.infrastructure.market_data import yahoo_gateway
from stockk.infrastructure.market_data.cache import SQLiteMarketDataCache
from stockk.infrastructure.market_data.cached_provider import CachedMarketDataProvider
from stockk.infrastructure.market_data.symbols import to_yahoo_symbol
from stockk.infrastructure.market_data.throttle import ThrottledMarketDataProvider
from stockk.infrastructure.market_data.yahoo_gateway import (
    YahooFinanceGateway,
    YahooNoDataError,
    YahooRateLimitError,
    _plain_rows,
)
from stockk.infrastructure.market_data.yahoo_provider import YahooMarketDataProvider

INSTRUMENT = Instrument("RELIANCE", Exchange.NSE)
NOW = datetime(2026, 12, 2, 10, 0, tzinfo=UTC)
SOURCE = SourceRef("test-provider", "https://example.test/quote")


def quote(as_of: datetime = NOW) -> Quote:
    return Quote(INSTRUMENT, Decimal("123.4500"), Decimal("120.00"), 500, as_of)


def bar() -> PriceBar:
    return PriceBar(
        INSTRUMENT,
        date(2026, 12, 1),
        Decimal("120.00"),
        Decimal("130.00"),
        Decimal("115.00"),
        Decimal("123.4500"),
        500,
    )


def sourced_quote(
    value: Quote | None = None,
    *,
    retrieved_at: datetime = NOW,
    from_cache: bool = False,
) -> Sourced[Quote]:
    return Sourced(value or quote(), SOURCE, retrieved_at, from_cache)


def sourced_history(
    value: tuple[PriceBar, ...] | None = None,
    *,
    retrieved_at: datetime = NOW,
    from_cache: bool = False,
) -> Sourced[tuple[PriceBar, ...]]:
    return Sourced(value or (bar(),), SOURCE, retrieved_at, from_cache)


class FakeProvider:
    name = "test-provider"

    def __init__(self) -> None:
        self.quote_error: Exception | None = None
        self.history_error: Exception | None = None
        self.quote_calls = 0
        self.history_calls = 0
        self.fundamentals_calls = 0
        self.quote_result = sourced_quote()
        self.history_result = sourced_history()
        self.fundamentals_error: Exception | None = None
        self.fundamentals_result = Sourced(
            FundamentalsSnapshot(
                INSTRUMENT,
                NOW,
                None,
                Decimal("1000"),
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
            ),
            SOURCE,
            NOW,
            False,
        )

    async def get_quote(self, instrument: Instrument) -> Sourced[Quote]:
        self.quote_calls += 1
        if self.quote_error is not None:
            raise self.quote_error
        return self.quote_result

    async def get_price_history(
        self, instrument: Instrument, start: date, end: date
    ) -> Sourced[tuple[PriceBar, ...]]:
        self.history_calls += 1
        if self.history_error is not None:
            raise self.history_error
        return self.history_result

    async def get_fundamentals(self, instrument: Instrument) -> Sourced[FundamentalsSnapshot]:
        self.fundamentals_calls += 1
        if self.fundamentals_error is not None:
            raise self.fundamentals_error
        return self.fundamentals_result


class FakeGateway:
    def __init__(self) -> None:
        self.quote_data: dict[str, object] | None = {
            "price": 123.45,
            "previous_close": 120.0,
            "volume": 500.0,
        }
        self.history_rows: list[dict[str, object]] = [
            {
                "trading_date": "2026-12-01",
                "open": 120.0,
                "high": 130.0,
                "low": 115.0,
                "close": 123.45,
                "volume": 500,
            }
        ]
        self.error: Exception | None = None
        self.requested_history: tuple[str, date, date] | None = None
        self.fundamentals_data: dict[str, object] = {"marketCap": 1000}

    def fetch_quote(self, symbol: str) -> dict[str, object] | None:
        if self.error is not None:
            raise self.error
        return self.quote_data

    def fetch_history(
        self, symbol: str, start: date, end_exclusive: date
    ) -> list[dict[str, object]]:
        self.requested_history = (symbol, start, end_exclusive)
        if self.error is not None:
            raise self.error
        return self.history_rows

    def fetch_fundamentals(self, symbol: str) -> dict[str, object]:
        if self.error is not None:
            raise self.error
        return self.fundamentals_data


class FakeFrame:
    def __init__(self, rows: list[tuple[FakeIndex, dict[str, object]]]) -> None:
        self.rows = rows
        self.subset: list[str] | None = None

    @property
    def empty(self) -> bool:
        return not self.rows

    def dropna(self, *, subset: list[str]) -> FakeFrame:
        self.subset = subset
        clean: list[tuple[FakeIndex, dict[str, object]]] = []
        for index, row in self.rows:
            has_all_values = True
            for key in subset:
                value = row[key]
                if value is None or (isinstance(value, float) and math.isnan(value)):
                    has_all_values = False
                    break
            if has_all_values:
                clean.append((index, row))
        return FakeFrame(clean)

    def iterrows(self) -> list[tuple[FakeIndex, dict[str, object]]]:
        return self.rows


class FakeIndex:
    def __init__(self, day: date) -> None:
        self.day = day

    def date(self) -> date:
        return self.day


class FakeClock:
    def __init__(self, now: datetime = NOW) -> None:
        self.now = now
        self.sleeps: list[float] = []

    def __call__(self) -> datetime:
        return self.now

    async def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += timedelta(seconds=seconds)


class SequenceProvider:
    name = "sequence"

    def __init__(self, outcomes: list[Exception | Sourced[Quote]]) -> None:
        self.outcomes = outcomes
        self.calls = 0

    async def get_quote(self, instrument: Instrument) -> Sourced[Quote]:
        self.calls += 1
        result = self.outcomes.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    async def get_price_history(
        self, instrument: Instrument, start: date, end: date
    ) -> Sourced[tuple[PriceBar, ...]]:
        raise NotImplementedError

    async def get_fundamentals(self, instrument: Instrument) -> Sourced[FundamentalsSnapshot]:
        raise NotImplementedError


@pytest.mark.parametrize(("exchange", "expected"), [("NSE", "RELIANCE.NS"), ("BSE", "RELIANCE.BO")])
def test_symbols_map_exchange(exchange: str, expected: str) -> None:
    instrument = Instrument("RELIANCE", Exchange(exchange))
    assert to_yahoo_symbol(instrument) == expected


@pytest.mark.anyio
async def test_yahoo_provider_converts_quote_and_inclusive_history_end() -> None:
    gateway = FakeGateway()
    provider = YahooMarketDataProvider(gateway, clock=lambda: NOW)

    result = await provider.get_quote(INSTRUMENT)
    history = await provider.get_price_history(INSTRUMENT, date(2026, 1, 1), date(2026, 1, 3))

    assert result.value.price == Decimal("123.45")
    assert result.value.previous_close == Decimal("120.0")
    assert result.retrieved_at == NOW
    assert result.from_cache is False
    assert history.value[0].close == Decimal("123.45")
    assert gateway.requested_history == (
        "RELIANCE.NS",
        date(2026, 1, 1),
        date(2026, 1, 4),
    )


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("failure", "expected"),
    [
        (YahooRateLimitError(), ProviderRateLimitedError),
        (YahooNoDataError(), NotFoundError),
        (RuntimeError("private provider details"), ExternalServiceUnavailableError),
    ],
)
async def test_yahoo_provider_maps_gateway_errors(
    failure: Exception, expected: type[Exception]
) -> None:
    gateway = FakeGateway()
    gateway.error = failure
    provider = YahooMarketDataProvider(gateway, clock=lambda: NOW)
    with pytest.raises(expected) as raised:
        await provider.get_quote(INSTRUMENT)
    assert "private provider details" not in str(raised.value)


@pytest.mark.anyio
async def test_yahoo_provider_rejects_empty_and_non_finite_data() -> None:
    gateway = FakeGateway()
    provider = YahooMarketDataProvider(gateway, clock=lambda: NOW)
    gateway.quote_data = None
    with pytest.raises(NotFoundError):
        await provider.get_quote(INSTRUMENT)
    gateway.quote_data = {"price": float("nan"), "previous_close": 2, "volume": 0}
    with pytest.raises(ExternalServiceUnavailableError):
        await provider.get_quote(INSTRUMENT)
    gateway.history_rows = []
    with pytest.raises(NotFoundError):
        await provider.get_price_history(INSTRUMENT, date(2026, 1, 1), date(2026, 1, 2))


@pytest.mark.anyio
@pytest.mark.parametrize(
    "quote_data",
    [
        {"price": True, "previous_close": 1, "volume": 0},
        {"price": 1, "previous_close": 1, "volume": 0.5},
        {"price": 0, "previous_close": 1, "volume": 0},
        {"price": 1, "previous_close": 1, "volume": -1},
        {"price": 1, "volume": 1},
    ],
)
async def test_yahoo_provider_maps_invalid_quote_values(
    quote_data: dict[str, object],
) -> None:
    gateway = FakeGateway()
    gateway.quote_data = quote_data
    with pytest.raises(ExternalServiceUnavailableError):
        await YahooMarketDataProvider(gateway, clock=lambda: NOW).get_quote(INSTRUMENT)


@pytest.mark.anyio
async def test_yahoo_provider_maps_history_gateway_errors_and_invalid_rows() -> None:
    gateway = FakeGateway()
    provider = YahooMarketDataProvider(gateway, clock=lambda: NOW)
    gateway.error = YahooRateLimitError()
    with pytest.raises(ProviderRateLimitedError):
        await provider.get_price_history(INSTRUMENT, date(2026, 1, 1), date(2026, 1, 2))
    gateway.error = YahooNoDataError()
    with pytest.raises(NotFoundError):
        await provider.get_price_history(INSTRUMENT, date(2026, 1, 1), date(2026, 1, 2))
    gateway.error = RuntimeError("private provider details")
    with pytest.raises(ExternalServiceUnavailableError):
        await provider.get_price_history(INSTRUMENT, date(2026, 1, 1), date(2026, 1, 2))
    gateway.error = None
    gateway.history_rows[0]["open"] = "NaN"
    with pytest.raises(ExternalServiceUnavailableError):
        await provider.get_price_history(INSTRUMENT, date(2026, 1, 1), date(2026, 1, 2))
    with pytest.raises(ExternalServiceUnavailableError):
        await provider.get_price_history(INSTRUMENT, date.min, date.max)


@pytest.mark.anyio
async def test_yahoo_fundamentals_normalize_metrics_and_missing_values() -> None:
    gateway = FakeGateway()
    gateway.fundamentals_data = {
        "marketCap": 1000,
        "trailingPE": 12.5,
        "priceToBook": 2.25,
        "trailingEps": 5.5,
        "trailingAnnualDividendYield": 0.02,
        "dividendYield": 0.45,
        "returnOnEquity": 0.18,
        "debtToEquity": 45.0,
        "totalRevenue": 5000,
        "netIncomeToCommon": 250,
    }

    result = await YahooMarketDataProvider(gateway, clock=lambda: NOW).get_fundamentals(INSTRUMENT)

    assert result.value.as_of == NOW
    assert result.value.period_end is None
    assert result.value.market_cap == Decimal("1000")
    assert result.value.pe_ratio == Decimal("12.5")
    assert result.value.pb_ratio == Decimal("2.25")
    assert result.value.eps == Decimal("5.5")
    assert result.value.dividend_yield == Decimal("0.02")
    assert result.value.roe == Decimal("0.18")
    assert result.value.debt_to_equity == Decimal("0.45")
    assert result.value.revenue == Decimal("5000")
    assert result.value.net_income == Decimal("250")

    gateway.fundamentals_data = {"marketCap": 1}
    partial = await YahooMarketDataProvider(gateway, clock=lambda: NOW).get_fundamentals(INSTRUMENT)
    assert partial.value.market_cap == Decimal("1")
    assert partial.value.pe_ratio is None
    assert partial.value.missing_fields == (
        "pe_ratio",
        "pb_ratio",
        "eps",
        "dividend_yield",
        "roe",
        "debt_to_equity",
        "revenue",
        "net_income",
    )


@pytest.mark.anyio
async def test_yahoo_dividend_yield_falls_back_to_percentage_points() -> None:
    gateway = FakeGateway()
    gateway.fundamentals_data = {
        "trailingAnnualDividendYield": 0.0,
        "dividendYield": 0.45,
        "dividendRate": 6.0,
        "currentPrice": 1341.6,
    }

    result = await YahooMarketDataProvider(gateway, clock=lambda: NOW).get_fundamentals(INSTRUMENT)

    assert result.value.dividend_yield == Decimal("0.0045")


@pytest.mark.anyio
async def test_yahoo_dividend_yield_above_sanity_limit_is_missing() -> None:
    gateway = FakeGateway()
    gateway.fundamentals_data = {"marketCap": 1, "dividendYield": 30}

    result = await YahooMarketDataProvider(gateway, clock=lambda: NOW).get_fundamentals(INSTRUMENT)

    assert result.value.dividend_yield is None


@pytest.mark.anyio
async def test_yahoo_fundamentals_reject_empty_nonfinite_and_rate_limited_data() -> None:
    gateway = FakeGateway()
    provider = YahooMarketDataProvider(gateway, clock=lambda: NOW)
    gateway.fundamentals_data = {}
    with pytest.raises(NotFoundError):
        await provider.get_fundamentals(INSTRUMENT)
    for value in (float("nan"), float("inf"), float("-inf")):
        gateway.fundamentals_data = {"marketCap": value}
        with pytest.raises(ExternalServiceUnavailableError):
            await provider.get_fundamentals(INSTRUMENT)
    gateway.error = YahooRateLimitError()
    with pytest.raises(ProviderRateLimitedError):
        await provider.get_fundamentals(INSTRUMENT)


def test_gateway_drops_rows_with_missing_or_nan_ohlcv() -> None:
    frame = FakeFrame(
        [
            (
                FakeIndex(date(2026, 1, 1)),
                {"Open": 1.0, "High": 2.0, "Low": 0.5, "Close": 1.5, "Volume": 10},
            ),
            (
                FakeIndex(date(2026, 1, 2)),
                {"Open": 1.0, "High": 2.0, "Low": 0.5, "Close": float("nan"), "Volume": 10},
            ),
        ]
    )
    rows = _plain_rows(frame)  # type: ignore[arg-type]
    assert len(rows) == 1
    assert rows[0]["trading_date"] == "2026-01-01"
    assert frame.subset == ["Open", "High", "Low", "Close", "Volume"]


def test_yahoo_gateway_configures_yfinance_to_raise_provider_errors() -> None:
    YahooFinanceGateway()

    assert yf.config.debug.hide_exceptions is False


def test_yahoo_gateway_uses_fast_info_and_returns_plain_quote_data(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frame = FakeFrame(
        [
            (
                FakeIndex(date(2026, 1, 1)),
                {"Open": 1.0, "High": 2.0, "Low": 0.5, "Close": 1.5, "Volume": 10},
            ),
            (
                FakeIndex(date(2026, 1, 2)),
                {"Open": 2.0, "High": 3.0, "Low": 1.5, "Close": 2.5, "Volume": 20},
            ),
        ]
    )

    class FakeTicker:
        fast_info = type("FastInfo", (), {"last_price": 2.75})()

        def history(self, **kwargs: object) -> FakeFrame:
            assert kwargs["period"] == "5d"
            return frame

    monkeypatch.setattr(yf, "Ticker", lambda _symbol: FakeTicker())
    result = YahooFinanceGateway().fetch_quote("RELIANCE.NS")

    assert result is not None
    assert result == {"price": 2.75, "previous_close": 1.5, "volume": 20}
    assert all(type(value) in (float, int) for value in result.values())


def test_yahoo_gateway_returns_no_quote_without_two_daily_closes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeTicker:
        fast_info = type("FastInfo", (), {"last_price": 2.75})()

        def history(self, **kwargs: object) -> FakeFrame:
            return FakeFrame([])

    monkeypatch.setattr(yf, "Ticker", lambda _symbol: FakeTicker())
    assert YahooFinanceGateway().fetch_quote("RELIANCE.NS") is None


def test_yahoo_gateway_translates_quote_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeTicker:
        @property
        def fast_info(self) -> object:
            raise yf.exceptions.YFRateLimitError()

    monkeypatch.setattr(yf, "Ticker", lambda _symbol: FakeTicker())
    with pytest.raises(YahooRateLimitError):
        YahooFinanceGateway().fetch_quote("RELIANCE.NS")


def test_yahoo_gateway_fetches_history_as_plain_python(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requested: dict[str, object] = {}
    frame = FakeFrame(
        [
            (
                FakeIndex(date(2026, 1, 2)),
                {"Open": 2.0, "High": 3.0, "Low": 1.5, "Close": 2.5, "Volume": 20},
            )
        ]
    )

    class FakeTicker:
        @property
        def fast_info(self) -> object:
            raise AssertionError("history path does not request fast info")

        def history(self, **kwargs: object) -> FakeFrame:
            requested.update(kwargs)
            return frame

    monkeypatch.setattr(yf, "Ticker", lambda _symbol: FakeTicker())
    result = YahooFinanceGateway().fetch_history("RELIANCE.NS", date(2026, 1, 1), date(2026, 1, 3))

    assert result == [
        {
            "trading_date": "2026-01-02",
            "open": 2.0,
            "high": 3.0,
            "low": 1.5,
            "close": 2.5,
            "volume": 20,
        }
    ]
    assert requested["start"] == "2026-01-01"
    assert requested["end"] == "2026-01-03"


def test_yahoo_gateway_reads_info_once_and_returns_a_plain_dict(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeTicker:
        info_reads = 0

        @property
        def info(self) -> dict[str, object]:
            self.info_reads += 1
            return {"marketCap": 1000, "returnOnEquity": 0.12}

    ticker = FakeTicker()
    ticker_calls = 0

    def make_ticker(_symbol: str) -> FakeTicker:
        nonlocal ticker_calls
        ticker_calls += 1
        return ticker

    monkeypatch.setattr(yf, "Ticker", make_ticker)
    result = YahooFinanceGateway().fetch_fundamentals("RELIANCE.NS")

    assert result == {"marketCap": 1000, "returnOnEquity": 0.12}
    assert type(result) is dict
    assert ticker_calls == 1
    assert ticker.info_reads == 1


def test_yahoo_gateway_translates_rate_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeTicker:
        @property
        def fast_info(self) -> object:
            raise AssertionError("history path does not request fast info")

        def history(self, **kwargs: object) -> FakeFrame:
            raise yf.exceptions.YFRateLimitError()

    monkeypatch.setattr(yf, "Ticker", lambda _symbol: FakeTicker())
    with pytest.raises(YahooRateLimitError):
        YahooFinanceGateway().fetch_history("RELIANCE.NS", date(2026, 1, 1), date(2026, 1, 3))


def test_yahoo_gateway_translates_no_data_errors() -> None:
    error = yf.exceptions.YFPricesMissingError(
        ticker="RELIANCE.NS",
        debug_info={},
    )
    assert isinstance(yahoo_gateway._translate_yahoo_error(error), YahooNoDataError)
    original = RuntimeError("untranslated")
    assert yahoo_gateway._translate_yahoo_error(original) is original


@pytest.mark.anyio
async def test_throttle_retries_rate_limits_and_enforces_cooldown() -> None:
    clock = FakeClock()
    provider = SequenceProvider([ProviderRateLimitedError(), sourced_quote()])
    throttled = ThrottledMarketDataProvider(
        provider,
        min_interval_seconds=0,
        max_retries=1,
        cooldown_seconds=60,
        clock=clock,
        sleep=clock.sleep,
        jitter=lambda: 0,
    )

    result = await throttled.get_quote(INSTRUMENT)
    assert result.value == quote()
    assert provider.calls == 2
    assert clock.sleeps == [0.5]
    with pytest.raises(ProviderRateLimitedError):
        await throttled.get_quote(INSTRUMENT)
    assert provider.calls == 2
    clock.now += timedelta(seconds=60)
    provider.outcomes.append(sourced_quote())
    assert (await throttled.get_quote(INSTRUMENT)).value == quote()


@pytest.mark.anyio
async def test_throttle_retries_transient_errors_and_limits_concurrency() -> None:
    clock = FakeClock()
    provider = FakeProvider()
    active = 0
    maximum_active = 0

    async def delayed_quote(instrument: Instrument) -> Sourced[Quote]:
        nonlocal active, maximum_active
        active += 1
        maximum_active = max(maximum_active, active)
        await asyncio.sleep(0)
        active -= 1
        return sourced_quote()

    provider.get_quote = delayed_quote  # type: ignore[method-assign]
    transient = SequenceProvider([ExternalServiceUnavailableError(), sourced_quote()])
    retrying = ThrottledMarketDataProvider(
        transient,
        min_interval_seconds=0,
        max_retries=1,
        cooldown_seconds=60,
        clock=clock,
        sleep=clock.sleep,
        jitter=lambda: 0,
    )
    assert (await retrying.get_quote(INSTRUMENT)).value == quote()
    assert transient.calls == 2
    assert clock.sleeps == [0.5]

    throttled = ThrottledMarketDataProvider(
        provider,
        min_interval_seconds=0,
        max_retries=0,
        cooldown_seconds=0,
        clock=clock,
        sleep=clock.sleep,
    )
    await asyncio.gather(
        throttled.get_quote(INSTRUMENT),
        throttled.get_quote(INSTRUMENT),
        throttled.get_quote(INSTRUMENT),
    )
    assert maximum_active == 1


@pytest.mark.anyio
async def test_throttle_honours_minimum_interval() -> None:
    clock = FakeClock()
    provider = FakeProvider()
    throttled = ThrottledMarketDataProvider(
        provider,
        min_interval_seconds=1,
        max_retries=0,
        cooldown_seconds=0,
        clock=clock,
        sleep=clock.sleep,
    )

    await throttled.get_quote(INSTRUMENT)
    await throttled.get_quote(INSTRUMENT)
    assert clock.sleeps == [1]


@pytest.mark.anyio
async def test_one_throttle_enforces_interval_across_all_yahoo_operations() -> None:
    clock = FakeClock()
    provider = FakeProvider()
    throttled = ThrottledMarketDataProvider(
        provider,
        min_interval_seconds=1,
        max_retries=0,
        cooldown_seconds=60,
        clock=clock,
        sleep=clock.sleep,
    )

    await throttled.get_quote(INSTRUMENT)
    await throttled.get_price_history(INSTRUMENT, date(2026, 1, 1), date(2026, 1, 2))
    await throttled.get_fundamentals(INSTRUMENT)

    assert provider.quote_calls == 1
    assert provider.history_calls == 1
    assert provider.fundamentals_calls == 1
    assert clock.sleeps == [1, 1]


@pytest.mark.anyio
async def test_sqlite_cache_round_trips_quote_history_and_expiry(tmp_path: Path) -> None:
    cache = SQLiteMarketDataCache(tmp_path / "market.sqlite")
    original_quote = sourced_quote()
    original_history = sourced_history()

    await cache.store_quote(original_quote, 60)
    await cache.store_history(INSTRUMENT, date(2026, 1, 1), date(2026, 1, 5), original_history, 60)
    quote_entry = await cache.get_quote(INSTRUMENT)
    history_entry = await cache.get_history(INSTRUMENT, date(2026, 1, 1), date(2026, 1, 5))

    assert quote_entry is not None
    assert quote_entry.sourced.value == original_quote.value
    assert quote_entry.sourced.source == SOURCE
    assert quote_entry.sourced.retrieved_at == NOW
    assert quote_entry.sourced.from_cache is True
    assert quote_entry.is_fresh(NOW + timedelta(seconds=59))
    assert not quote_entry.is_fresh(NOW + timedelta(seconds=60))
    assert history_entry is not None
    assert history_entry.sourced.value == original_history.value
    assert history_entry.sourced.value[0].close == Decimal("123.4500")
    await cache.check_ready()


@pytest.mark.anyio
async def test_corrupt_cache_row_is_deleted_and_treated_as_miss(tmp_path: Path) -> None:
    path = tmp_path / "market.sqlite"
    cache = SQLiteMarketDataCache(path)
    await cache.store_quote(sourced_quote(), 60)
    connection = sqlite3.connect(path)
    connection.execute(
        "UPDATE market_data_cache SET payload = ? WHERE kind = ?",
        ("not-json", "quote"),
    )
    connection.commit()
    connection.close()

    assert await cache.get_quote(INSTRUMENT) is None
    connection = sqlite3.connect(path)
    remaining = connection.execute(
        "SELECT COUNT(*) FROM market_data_cache WHERE kind = ?", ("quote",)
    ).fetchone()
    connection.close()
    assert remaining == (0,)


@pytest.mark.anyio
async def test_sqlite_cache_treats_invalid_json_and_payloads_as_misses(tmp_path: Path) -> None:
    cache = SQLiteMarketDataCache(tmp_path / "market.sqlite")
    await cache.store_quote(sourced_quote(), 60)
    path = tmp_path / "market.sqlite"
    invalid_quote = {
        "instrument": {"symbol": "RELIANCE", "exchange": "NSE"},
        "price": "1",
        "previous_close": "1",
        "volume": 1,
        "as_of": NOW.isoformat(),
    }
    bad_payloads = [
        "not-json",
        "[]",
        "{}",
        json.dumps(
            {
                **invalid_quote,
                "instrument": {"symbol": "RELIANCE", "exchange": "NSE", "name": 1},
            }
        ),
        json.dumps({**invalid_quote, "price": 1}),
        json.dumps({**invalid_quote, "price": "not-a-decimal"}),
        json.dumps({**invalid_quote, "volume": True}),
        json.dumps({**invalid_quote, "as_of": "2026-12-02T10:00:00"}),
    ]
    for payload in bad_payloads:
        connection = sqlite3.connect(path)
        connection.execute(
            "UPDATE market_data_cache SET payload = ? WHERE kind = ?",
            (payload, "quote"),
        )
        connection.commit()
        connection.close()
        assert await cache.get_quote(INSTRUMENT) is None
        await cache.store_quote(sourced_quote(), 60)


@pytest.mark.anyio
async def test_sqlite_cache_unreadable_path_is_a_logged_miss(tmp_path: Path) -> None:
    blocker = tmp_path / "not-a-directory"
    blocker.write_text("not a directory", encoding="utf-8")
    cache = SQLiteMarketDataCache(blocker / "market.sqlite")

    assert await cache.get_quote(INSTRUMENT) is None
    await cache.store_quote(sourced_quote(), 60)


@pytest.mark.anyio
async def test_cache_readiness_fails_when_round_trip_is_removed(tmp_path: Path) -> None:
    path = tmp_path / "market.sqlite"
    cache = SQLiteMarketDataCache(path)
    await cache.check_ready()
    connection = sqlite3.connect(path)
    connection.execute(
        """
        CREATE TRIGGER remove_readiness AFTER INSERT ON market_data_cache
        WHEN NEW.kind = 'readiness'
        BEGIN
            DELETE FROM market_data_cache WHERE kind = 'readiness';
        END
        """
    )
    connection.commit()
    connection.close()

    with pytest.raises(sqlite3.DatabaseError, match="round trip failed"):
        await cache.check_ready()


@pytest.mark.anyio
async def test_cached_provider_cache_hit_miss_stale_fallback_and_not_found(tmp_path: Path) -> None:
    cache = SQLiteMarketDataCache(tmp_path / "market.sqlite")
    inner = FakeProvider()
    clock = FakeClock()
    cached = CachedMarketDataProvider(
        inner,
        cache,
        quote_ttl_seconds=10,
        history_ttl_seconds=10,
        clock=clock,
    )

    first = await cached.get_quote(INSTRUMENT)
    assert first.from_cache is False
    assert inner.quote_calls == 1
    second = await cached.get_quote(INSTRUMENT)
    assert second.from_cache is True
    assert inner.quote_calls == 1

    clock.now += timedelta(seconds=11)
    inner.quote_error = ExternalServiceUnavailableError()
    stale = await cached.get_quote(INSTRUMENT)
    assert stale.value == quote()
    assert stale.from_cache is True

    history = await cached.get_price_history(INSTRUMENT, date(2026, 1, 1), date(2026, 1, 3))
    assert history.from_cache is False
    inner.history_error = NotFoundError()
    with pytest.raises(NotFoundError):
        await cached.get_price_history(INSTRUMENT, date(2026, 1, 4), date(2026, 1, 5))


@pytest.mark.anyio
async def test_cached_provider_serves_stale_history_after_provider_failure(
    tmp_path: Path,
) -> None:
    inner = FakeProvider()
    clock = FakeClock()
    cached = CachedMarketDataProvider(
        inner,
        SQLiteMarketDataCache(tmp_path / "market.sqlite"),
        quote_ttl_seconds=10,
        history_ttl_seconds=10,
        clock=clock,
    )
    start, end = date(2026, 1, 1), date(2026, 1, 3)
    fresh = await cached.get_price_history(INSTRUMENT, start, end)
    assert fresh.from_cache is False
    clock.now += timedelta(seconds=11)
    inner.history_error = ProviderRateLimitedError()

    stale = await cached.get_price_history(INSTRUMENT, start, end)

    assert stale.value == fresh.value
    assert stale.from_cache is True
    assert stale.retrieved_at == NOW


@pytest.mark.anyio
async def test_cached_provider_re_raises_without_stale_entry(tmp_path: Path) -> None:
    inner = FakeProvider()
    inner.quote_error = ExternalServiceUnavailableError()
    cached = CachedMarketDataProvider(
        inner,
        SQLiteMarketDataCache(tmp_path / "market.sqlite"),
        quote_ttl_seconds=10,
        history_ttl_seconds=10,
    )
    with pytest.raises(ExternalServiceUnavailableError):
        await cached.get_quote(INSTRUMENT)


@pytest.mark.anyio
async def test_use_cases_preserve_source_provenance_and_validate_history_window() -> None:
    provider = FakeProvider()
    fetched_at = NOW - timedelta(minutes=5)
    provider.quote_result = sourced_quote(retrieved_at=fetched_at)

    quote_result = await GetQuote(provider)(INSTRUMENT)
    assert quote_result.retrieved_at == fetched_at
    assert quote_result.evidence.retrieved_at == fetched_at
    assert quote_result.evidence.source == SOURCE

    history_result = await GetPriceHistory(provider)(
        INSTRUMENT, date(2021, 12, 2), date(2026, 12, 2)
    )
    assert history_result.retrieved_at == NOW
    with pytest.raises(InvalidValueError, match="five years"):
        await GetPriceHistory(provider)(INSTRUMENT, date(2021, 12, 1), date(2026, 12, 2))
    with pytest.raises(InvalidValueError, match="on or before"):
        await GetPriceHistory(provider)(INSTRUMENT, date(2026, 12, 3), date(2026, 12, 2))


@pytest.mark.anyio
async def test_price_history_five_year_limit_handles_leap_day() -> None:
    provider = FakeProvider()
    use_case = GetPriceHistory(provider)

    await use_case(INSTRUMENT, date(2021, 2, 28), date(2026, 2, 28))
    with pytest.raises(InvalidValueError, match="five years"):
        await use_case(INSTRUMENT, date(2021, 2, 27), date(2026, 2, 28))
    await use_case(INSTRUMENT, date.min, date(5, 2, 1))
    await use_case(INSTRUMENT, date(2019, 2, 28), date(2024, 2, 29))
    with pytest.raises(InvalidValueError, match="five years"):
        await use_case(INSTRUMENT, date(2019, 2, 27), date(2024, 2, 29))


@pytest.mark.parametrize(
    "retrieved_at",
    [
        datetime(2026, 12, 2, 10, 0),
        datetime(2026, 12, 2, 15, 30, tzinfo=timezone(timedelta(hours=5, minutes=30))),
    ],
)
def test_sourced_rejects_naive_and_non_utc_retrieval_times(retrieved_at: datetime) -> None:
    with pytest.raises(InvalidValueError):
        Sourced(quote(), SOURCE, retrieved_at, False)


@pytest.mark.anyio
async def test_provider_port_contract_for_fake_and_cached_providers(tmp_path: Path) -> None:
    fake = FakeProvider()
    cached = CachedMarketDataProvider(
        fake,
        SQLiteMarketDataCache(tmp_path / "market.sqlite"),
        quote_ttl_seconds=60,
        history_ttl_seconds=60,
    )
    for provider in (fake, cached):
        sourced = await provider.get_quote(INSTRUMENT)
        assert isinstance(sourced, Sourced)
        assert sourced.source.provider == provider.name
        assert sourced.retrieved_at.tzinfo is UTC
        assert await provider.get_price_history(INSTRUMENT, date(2026, 1, 1), date(2026, 1, 2))
