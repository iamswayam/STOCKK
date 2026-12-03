from __future__ import annotations

import sqlite3
from collections.abc import Callable, Coroutine
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
import pytest

from stockk.application.errors import ExternalServiceUnavailableError
from stockk.application.ports.market_data import Sourced
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.fundamentals import FundamentalsSnapshot
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.domain.market.price_bar import PriceBar
from stockk.domain.market.quote import Quote
from stockk.domain.news.news_item import NewsItem
from stockk.infrastructure.market_data.cache import SQLiteMarketDataCache
from stockk.infrastructure.market_data.cached_provider import CachedMarketDataProvider
from stockk.infrastructure.news.cached_provider import CachedNewsProvider
from stockk.infrastructure.news.rss_provider import RSSNewsProvider

NOW = datetime(2026, 12, 3, 10, 0, tzinfo=UTC)
SOURCE = SourceRef("synthetic-feed", "https://example.com/feed.xml")
INSTRUMENT = Instrument("TCS", Exchange.NSE, name="Tata Consultancy Services")
FIXTURES = Path(__file__).parents[3] / "tests" / "fixtures" / "news"


def _fundamentals() -> FundamentalsSnapshot:
    return FundamentalsSnapshot(
        instrument=INSTRUMENT,
        as_of=NOW,
        period_end=None,
        market_cap=Decimal("1000.25"),
        pe_ratio=None,
        pb_ratio=Decimal("2.50"),
        eps=None,
        dividend_yield=Decimal("0.02"),
        roe=None,
        debt_to_equity=None,
        revenue=None,
        net_income=None,
    )


def _news() -> tuple[NewsItem, ...]:
    return (
        NewsItem(
            "Fictional TCS headline",
            "https://example.com/story",
            "Example Markets",
            NOW,
            INSTRUMENT,
        ),
        NewsItem(
            "Fictional market headline",
            "https://example.com/market",
            "Example Markets",
            NOW - timedelta(minutes=1),
        ),
    )


def _provider(
    urls: tuple[str, ...],
    handler: (
        Callable[[httpx.Request], httpx.Response]
        | Callable[[httpx.Request], Coroutine[Any, Any, httpx.Response]]
    ),
    *,
    max_items: int = 50,
) -> RSSNewsProvider:
    return RSSNewsProvider(
        urls,
        timeout_seconds=2,
        max_items=max_items,
        user_agent="STOCKK-test/0.1",
        transport=httpx.MockTransport(handler),
    )


@pytest.mark.anyio
async def test_sqlite_cache_round_trips_fundamentals_none_values_and_news_tuple(
    tmp_path: Path,
) -> None:
    cache = SQLiteMarketDataCache(tmp_path / "market.sqlite")
    fundamentals = Sourced(_fundamentals(), SOURCE, NOW, False)
    news = Sourced(_news(), SOURCE, NOW, False)

    await cache.store_fundamentals(fundamentals, 3600)
    await cache.store_news(INSTRUMENT, 10, news, 900)
    fundamentals_entry = await cache.get_fundamentals(INSTRUMENT)
    news_entry = await cache.get_news(INSTRUMENT, 10)

    assert fundamentals_entry is not None
    assert fundamentals_entry.sourced.value == fundamentals.value
    assert fundamentals_entry.sourced.value.pe_ratio is None
    assert fundamentals_entry.sourced.from_cache is True
    assert news_entry is not None
    assert news_entry.sourced.value == news.value
    assert news_entry.sourced.value[1].instrument is None


@pytest.mark.anyio
async def test_corrupt_fundamentals_and_news_cache_entries_are_misses(tmp_path: Path) -> None:
    path = tmp_path / "market.sqlite"
    cache = SQLiteMarketDataCache(path)
    await cache.store_fundamentals(
        Sourced(_fundamentals(), SOURCE, NOW, False),
        3600,
    )
    await cache.store_news(INSTRUMENT, 10, Sourced(_news(), SOURCE, NOW, False), 900)
    with sqlite3.connect(path) as connection:
        connection.execute(
            "UPDATE market_data_cache SET payload = ? WHERE kind = ?",
            ("not-json", "fundamentals"),
        )
        connection.execute(
            "UPDATE market_data_cache SET payload = ? WHERE kind = ?",
            ("{}", "news"),
        )

    assert await cache.get_fundamentals(INSTRUMENT) is None
    assert await cache.get_news(INSTRUMENT, 10) is None


@pytest.mark.anyio
async def test_fundamentals_and_news_serve_stale_values_only_on_service_failure(
    tmp_path: Path,
) -> None:
    class CombinedProvider:
        name = "synthetic"

        def __init__(self) -> None:
            self.fundamentals_error: Exception | None = None
            self.news_error: Exception | None = None
            self.fundamentals_calls = 0
            self.news_calls = 0

        async def get_quote(self, instrument: Instrument) -> Sourced[Quote]:
            raise NotImplementedError

        async def get_price_history(
            self, instrument: Instrument, start: date, end: date
        ) -> Sourced[tuple[PriceBar, ...]]:
            raise NotImplementedError

        async def get_fundamentals(self, instrument: Instrument) -> Sourced[FundamentalsSnapshot]:
            self.fundamentals_calls += 1
            if self.fundamentals_error is not None:
                raise self.fundamentals_error
            return Sourced(_fundamentals(), SOURCE, clock.now, False)

        async def get_news(
            self, instrument: Instrument | None, limit: int
        ) -> Sourced[tuple[NewsItem, ...]]:
            self.news_calls += 1
            if self.news_error is not None:
                raise self.news_error
            return Sourced(_news(), SOURCE, clock.now, False)

    class FakeClock:
        now = NOW

        def __call__(self) -> datetime:
            return self.now

    clock = FakeClock()
    inner = CombinedProvider()
    cache = SQLiteMarketDataCache(tmp_path / "market.sqlite")
    cached_fundamentals = CachedMarketDataProvider(
        inner,
        cache,
        quote_ttl_seconds=10,
        history_ttl_seconds=10,
        fundamentals_ttl_seconds=10,
        clock=clock,
    )
    cached_news = CachedNewsProvider(inner, cache, ttl_seconds=10, clock=clock)

    fresh_fundamentals = await cached_fundamentals.get_fundamentals(INSTRUMENT)
    fresh_news = await cached_news.get_news(INSTRUMENT, 10)
    clock.now += timedelta(seconds=11)
    inner.fundamentals_error = ExternalServiceUnavailableError()
    inner.news_error = ExternalServiceUnavailableError()

    stale_fundamentals = await cached_fundamentals.get_fundamentals(INSTRUMENT)
    stale_news = await cached_news.get_news(INSTRUMENT, 10)

    assert fresh_fundamentals.from_cache is False
    assert fresh_news.from_cache is False
    assert stale_fundamentals.value == fresh_fundamentals.value
    assert stale_fundamentals.from_cache is True
    assert stale_news.value == fresh_news.value
    assert stale_news.from_cache is True
    assert inner.fundamentals_calls == 2
    assert inner.news_calls == 2


@pytest.mark.anyio
async def test_rss_parser_filters_deduplicates_sorts_and_never_returns_body_fields() -> None:
    payload = (FIXTURES / "valid-rss.xml").read_bytes()
    seen_user_agents: list[str] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        seen_user_agents.append(request.headers["user-agent"])
        return httpx.Response(200, content=payload)

    provider = _provider(("https://feed.example/rss.xml",), handler)
    market = await provider.get_news(None, 50)
    specific = await provider.get_news(INSTRUMENT, 50)

    assert seen_user_agents == ["STOCKK-test/0.1", "STOCKK-test/0.1"]
    assert [item.title for item in market.value] == [
        "Fictional TCSX market note",
        "Fictional TCS earnings update",
        "Fictional market outlook",
    ]
    assert [item.title for item in specific.value] == ["Fictional TCS earnings update"]
    assert all(item.instrument == INSTRUMENT for item in specific.value)
    assert all(item.instrument is None for item in market.value)
    assert all("body text" not in item.title for item in market.value)


@pytest.mark.anyio
async def test_rss_provider_filters_by_whole_word_and_company_name() -> None:
    payload = b"""<?xml version="1.0"?>
    <rss version="2.0"><channel><title>Example Markets</title>
      <item><title>Fictional Tata Consultancy Services update</title>
        <link>https://example.com/company</link>
        <pubDate>Tue, 02 Dec 2025 10:00:00 GMT</pubDate></item>
      <item><title>Fictional TCSX update</title>
        <link>https://example.com/tcsx</link>
        <pubDate>Tue, 02 Dec 2025 11:00:00 GMT</pubDate></item>
    </channel></rss>"""

    async def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=payload)

    only_name = Instrument("TCS", Exchange.NSE, name="Tata Consultancy Services")
    provider = _provider(("https://feed.example/rss.xml",), handler)
    result = await provider.get_news(only_name, 1)

    assert len(result.value) == 1
    assert result.value[0].title == "Fictional Tata Consultancy Services update"


@pytest.mark.anyio
async def test_rss_provider_parses_simple_atom_feed() -> None:
    payload = b"""<?xml version="1.0"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <title>Example Atom Publisher</title>
      <entry><title>Fictional Atom headline</title>
        <link href="https://example.com/atom"/>
        <published>2025-12-02T10:00:00+05:30</published>
      </entry>
    </feed>"""

    async def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=payload)

    result = await _provider(("https://feed.example/atom",), handler).get_news(None, 10)

    assert len(result.value) == 1
    assert result.value[0].publisher == "Example Atom Publisher"
    assert result.value[0].published_at == datetime(2025, 12, 2, 4, 30, tzinfo=UTC)


@pytest.mark.anyio
async def test_rss_provider_tolerates_one_failed_feed_and_fails_when_all_fail() -> None:
    payload = (FIXTURES / "valid-rss.xml").read_bytes()

    async def partial_handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "bad.example":
            raise httpx.ConnectError("synthetic failure", request=request)
        return httpx.Response(200, content=payload)

    partial = _provider(
        ("https://bad.example/rss", "https://good.example/rss"),
        partial_handler,
    )
    assert (await partial.get_news(None, 10)).value

    async def failure_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("synthetic failure", request=request)

    failing = _provider(("https://bad.example/rss",), failure_handler)
    with pytest.raises(ExternalServiceUnavailableError):
        await failing.get_news(None, 10)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "filename",
    ["malformed-rss.xml", "hostile-rss.xml"],
)
async def test_rss_provider_rejects_malformed_and_hostile_xml(filename: str) -> None:
    payload = (FIXTURES / filename).read_bytes()

    async def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=payload)

    provider = _provider(("https://feed.example/rss.xml",), handler)
    with pytest.raises(ExternalServiceUnavailableError):
        await provider.get_news(None, 10)


@pytest.mark.anyio
async def test_rss_provider_enforces_response_size_and_maps_timeouts() -> None:
    async def large_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            content=b"<rss>" + b"x" * (2 * 1024 * 1024 + 1) + b"</rss>",
        )

    large = _provider(("https://feed.example/rss.xml",), large_handler)
    with pytest.raises(ExternalServiceUnavailableError):
        await large.get_news(None, 10)

    async def timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("synthetic timeout", request=request)

    timed_out = _provider(("https://feed.example/rss.xml",), timeout_handler)
    with pytest.raises(ExternalServiceUnavailableError):
        await timed_out.get_news(None, 10)


@pytest.mark.anyio
async def test_rss_provider_limits_redirects() -> None:
    async def redirect_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"Location": str(request.url)})

    provider = _provider(("https://feed.example/rss.xml",), redirect_handler)
    with pytest.raises(ExternalServiceUnavailableError):
        await provider.get_news(None, 10)


@pytest.mark.anyio
async def test_rss_provider_caps_requested_result_count_at_configured_maximum() -> None:
    payload = (FIXTURES / "valid-rss.xml").read_bytes()

    async def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=payload)

    provider = _provider(("https://feed.example/rss.xml",), handler, max_items=1)
    result = await provider.get_news(None, 50)

    assert len(result.value) == 1
    assert result.value[0].title == "Fictional TCSX market note"
