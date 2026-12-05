from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import httpx
import pytest

from stockk.application.errors import ExternalServiceUnavailableError
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.infrastructure.news.gdelt_provider import (
    GDELTNewsProvider,
    GDELTRequestThrottle,
    build_gdelt_query,
    parse_seendate,
)


def _provider(
    handler: httpx.MockTransport,
    *,
    throttle: GDELTRequestThrottle | None = None,
) -> GDELTNewsProvider:
    return GDELTNewsProvider(
        timeout_seconds=2,
        max_items=50,
        user_agent="STOCKK-test/0.1",
        transport=handler,
        throttle=throttle or GDELTRequestThrottle(interval_seconds=0),
    )


def test_gdelt_seendate_is_parsed_as_utc() -> None:
    assert parse_seendate("20261205T103015Z") == datetime(2026, 12, 5, 10, 30, 15, tzinfo=UTC)


@pytest.mark.anyio
async def test_gdelt_provider_rejects_text_plain_error_body() -> None:
    provider = _provider(
        httpx.MockTransport(
            lambda _request: httpx.Response(
                200,
                headers={"content-type": "text/plain"},
                content=b"query error",
            )
        )
    )

    with pytest.raises(ExternalServiceUnavailableError):
        await provider.get_news(None, 10)


@pytest.mark.anyio
async def test_gdelt_provider_rejects_empty_body() -> None:
    provider = _provider(
        httpx.MockTransport(
            lambda _request: httpx.Response(
                200,
                headers={"content-type": "application/json"},
                content=b"",
            )
        )
    )

    with pytest.raises(ExternalServiceUnavailableError):
        await provider.get_news(None, 10)


@pytest.mark.anyio
async def test_gdelt_provider_enforces_total_request_timeout() -> None:
    async def handler(_request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(0.05)
        return httpx.Response(
            200,
            headers={"content-type": "application/json"},
            json={"articles": []},
        )

    provider = GDELTNewsProvider(
        timeout_seconds=0.01,
        transport=httpx.MockTransport(handler),
        throttle=GDELTRequestThrottle(interval_seconds=0),
    )

    with pytest.raises(ExternalServiceUnavailableError):
        await provider.get_news(None, 10)


@pytest.mark.anyio
async def test_gdelt_provider_deduplicates_urls_and_titles_then_sorts_newest_first() -> None:
    articles = [
        {
            "title": "Market Rises",
            "url": "https://EXAMPLE.com/story#first",
            "domain": "example.com",
            "seendate": "20261205T103015Z",
        },
        {
            "title": "Duplicate URL headline",
            "url": "https://example.com/story#second",
            "domain": "example.com",
            "seendate": "20261205T104015Z",
        },
        {
            "title": "  MARKET   rises ",
            "url": "https://other.example/duplicate",
            "domain": "other.example",
            "seendate": "20261205T105015Z",
        },
        {
            "title": "Later headline",
            "url": "https://example.com/later",
            "domain": "example.com",
            "seendate": "20261205T113015Z",
        },
    ]

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"content-type": "application/json"},
            json={"articles": articles},
        )

    result = await _provider(httpx.MockTransport(handler)).get_news(None, 10)

    assert [item.title for item in result.value] == ["Later headline", "Market Rises"]
    assert [item.publisher for item in result.value] == ["example.com", "example.com"]


def test_gdelt_query_uses_name_and_ticker_or_falls_back_to_symbol() -> None:
    named = Instrument("TCS", Exchange.NSE, name="Tata Consultancy Services")
    unnamed = Instrument("RELIANCE", Exchange.NSE)

    assert build_gdelt_query(named) == (
        '("Tata Consultancy Services" OR TCS) sourcecountry:IN sourcelang:english'
    )
    assert build_gdelt_query(unnamed) == "RELIANCE sourcecountry:IN sourcelang:english"
    assert build_gdelt_query(None) == (
        '(Sensex OR Nifty OR "Indian stock market") sourcecountry:IN sourcelang:english'
    )


@pytest.mark.anyio
async def test_gdelt_throttle_spaces_concurrent_requests_with_fake_clock() -> None:
    class FakeClock:
        def __init__(self) -> None:
            self.now = 0.0
            self.starts: list[float] = []

        def __call__(self) -> float:
            return self.now

        async def sleep(self, seconds: float) -> None:
            self.now += seconds

    clock = FakeClock()
    throttle = GDELTRequestThrottle(clock=clock, sleep=clock.sleep)

    async def start_request() -> None:
        await throttle.wait()
        clock.starts.append(clock.now)

    await asyncio.gather(start_request(), start_request(), start_request())

    assert clock.starts == [0.0, 6.0, 12.0]
