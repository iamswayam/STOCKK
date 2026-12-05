from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient

from stockk.application.errors import (
    ExternalServiceUnavailableError,
    NotFoundError,
    ProviderRateLimitedError,
)
from stockk.application.ports.market_data import Sourced
from stockk.bootstrap.app import create_app
from stockk.core.config import Settings
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.fundamentals import FundamentalsSnapshot
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.domain.market.price_bar import PriceBar
from stockk.domain.market.quote import Quote
from stockk.domain.news.news_item import NewsItem

NOW = datetime(2026, 12, 3, 10, 0, tzinfo=UTC)
SOURCE = SourceRef("synthetic", "https://example.com/feed")
INSTRUMENT = Instrument("TCS", Exchange.NSE)


class FakeMarketDataProvider:
    name = "synthetic"

    async def get_quote(self, instrument: Instrument) -> Sourced[Quote]:
        raise NotImplementedError

    async def get_price_history(
        self, instrument: Instrument, start: date, end: date
    ) -> Sourced[tuple[PriceBar, ...]]:
        raise NotImplementedError


class FakeFundamentalsProvider:
    name = "synthetic"

    def __init__(self) -> None:
        self.error: Exception | None = None

    async def get_fundamentals(self, instrument: Instrument) -> Sourced[FundamentalsSnapshot]:
        if self.error is not None:
            raise self.error
        value = FundamentalsSnapshot(
            instrument,
            NOW,
            None,
            Decimal("123.4500"),
            None,
            Decimal("2.50"),
            None,
            Decimal("0.02"),
            None,
            None,
            None,
            None,
        )
        return Sourced(value, SOURCE, NOW, True)


class FakeNewsProvider:
    name = "synthetic"

    def __init__(self) -> None:
        self.error: Exception | None = None
        self.requested_instruments: list[Instrument | None] = []
        self.requested_limits: list[int] = []

    async def get_news(
        self, instrument: Instrument | None, limit: int
    ) -> Sourced[tuple[NewsItem, ...]]:
        self.requested_instruments.append(instrument)
        self.requested_limits.append(limit)
        if self.error is not None:
            raise self.error
        item = NewsItem(
            "Fictional market-wide headline",
            "https://example.com/news",
            "Example Publisher",
            NOW,
            instrument,
        )
        return Sourced((item,), SOURCE, NOW, True)


class EmptyInstrumentDirectory:
    def search(self, _query: str, _limit: int) -> tuple[Instrument, ...]:
        return ()


def build_client(
    fundamentals: FakeFundamentalsProvider,
    news: FakeNewsProvider,
) -> AsyncClient:
    app = create_app(
        Settings(environment="test", news_feed_urls=("https://example.com/feed.xml",)),
        market_data_provider=FakeMarketDataProvider(),
        readiness_probes=(),
        fundamentals_provider=fundamentals,
        news_provider=news,
        instrument_directory=EmptyInstrumentDirectory(),
    )
    return AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://testserver",
    )


@pytest.mark.anyio
async def test_fundamentals_and_news_routes_serialize_evidence_and_cache_state() -> None:
    fundamentals = FakeFundamentalsProvider()
    news = FakeNewsProvider()
    async with build_client(fundamentals, news) as client:
        fundamentals_response = await client.get(
            "/api/v1/instruments/NSE/TCS/fundamentals",
            headers={"X-Request-ID": "fundamentals-req"},
        )
        instrument_news_response = await client.get(
            "/api/v1/instruments/NSE/TCS/news?limit=7",
            headers={"X-Request-ID": "instrument-news-req"},
        )
        market_news_response = await client.get(
            "/api/v1/news?limit=4",
            headers={"X-Request-ID": "market-news-req"},
        )

    assert fundamentals_response.status_code == 200
    assert fundamentals_response.headers["x-request-id"] == "fundamentals-req"
    fundamentals_data = fundamentals_response.json()
    assert fundamentals_data["market_cap"] == "123.4500"
    assert fundamentals_data["pe_ratio"] is None
    assert fundamentals_data["pb_ratio"] == "2.50"
    assert fundamentals_data["missing_fields"] == [
        "pe_ratio",
        "eps",
        "roe",
        "debt_to_equity",
        "revenue",
        "net_income",
    ]
    assert fundamentals_data["from_cache"] is True
    assert fundamentals_data["evidence"]["kind"] == "FUNDAMENTALS"

    assert instrument_news_response.status_code == 200
    assert instrument_news_response.headers["x-request-id"] == "instrument-news-req"
    assert news.requested_instruments == [INSTRUMENT, None]
    assert news.requested_limits == [7, 4]
    news_data = market_news_response.json()
    assert news_data["from_cache"] is True
    assert news_data["items"][0]["title"] == "Fictional market-wide headline"
    assert news_data["items"][0]["url"] == "https://example.com/news"
    assert news_data["items"][0]["publisher"] == "Example Publisher"
    assert news_data["items"][0]["evidence_id"].startswith("ev_")
    assert not {"body", "summary", "description", "content"}.intersection(news_data["items"][0])
    assert "evidence" not in news_data["items"][0]


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("failure", "status", "code"),
    [
        (NotFoundError(), 404, "not_found"),
        (ExternalServiceUnavailableError(), 503, "external_service_unavailable"),
        (ProviderRateLimitedError(), 503, "provider_rate_limited"),
    ],
)
async def test_new_routes_map_provider_failures_to_problem_json(
    failure: Exception, status: int, code: str
) -> None:
    fundamentals = FakeFundamentalsProvider()
    news = FakeNewsProvider()
    fundamentals.error = failure
    news.error = failure
    async with build_client(fundamentals, news) as client:
        fundamentals_response = await client.get(
            "/api/v1/instruments/NSE/TCS/fundamentals",
            headers={"X-Request-ID": "failure-fund"},
        )
        news_response = await client.get(
            "/api/v1/news",
            headers={"X-Request-ID": "failure-news"},
        )
        instrument_news_response = await client.get(
            "/api/v1/instruments/NSE/TCS/news",
            headers={"X-Request-ID": "failure-instrument-news"},
        )

    for response, request_id in (
        (fundamentals_response, "failure-fund"),
        (news_response, "failure-news"),
        (instrument_news_response, "failure-instrument-news"),
    ):
        assert response.status_code == status
        assert response.headers["content-type"].startswith("application/problem+json")
        assert response.headers["x-request-id"] == request_id
        assert response.json()["code"] == code
        assert response.json()["request_id"] == request_id


@pytest.mark.anyio
async def test_news_route_validates_limit_and_invalid_instrument() -> None:
    async with build_client(FakeFundamentalsProvider(), FakeNewsProvider()) as client:
        invalid_limit = await client.get("/api/v1/news?limit=51")
        invalid_instrument = await client.get("/api/v1/instruments/NSE/%20/news")

    assert invalid_limit.status_code == 422
    assert invalid_limit.json()["code"] == "request_validation_error"
    assert invalid_instrument.status_code == 422
    assert invalid_instrument.json()["code"] == "invalid_value"


@pytest.mark.anyio
async def test_news_without_configured_feeds_returns_empty_unconfigured_response() -> None:
    app = create_app(
        Settings(environment="test", news_source="none"),
        market_data_provider=FakeMarketDataProvider(),
        readiness_probes=(),
        fundamentals_provider=FakeFundamentalsProvider(),
        news_provider=FakeNewsProvider(),
    )
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://testserver",
    ) as client:
        market_response = await client.get("/api/v1/news")
        instrument_response = await client.get("/api/v1/instruments/NSE/TCS/news")

    for response in (market_response, instrument_response):
        assert response.status_code == 200
        assert response.json() == {"items": [], "configured": False}


@pytest.mark.anyio
async def test_gdelt_news_is_configured_by_default() -> None:
    class FakeInstrumentDirectory:
        def search(self, query: str, limit: int) -> tuple[Instrument, ...]:
            assert query == "RELIANCE"
            assert limit == 50
            return (Instrument("RELIANCE", Exchange.NSE, name="Reliance Industries Limited"),)

    news = FakeNewsProvider()
    app = create_app(
        Settings(environment="test"),
        market_data_provider=FakeMarketDataProvider(),
        readiness_probes=(),
        fundamentals_provider=FakeFundamentalsProvider(),
        news_provider=news,
        instrument_directory=FakeInstrumentDirectory(),
    )
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://testserver",
    ) as client:
        market_response = await client.get("/api/v1/news")
        instrument_response = await client.get("/api/v1/instruments/NSE/RELIANCE/news")

    assert market_response.status_code == 200
    assert instrument_response.status_code == 200
    assert market_response.json()["configured"] is True
    assert instrument_response.json()["configured"] is True
    assert news.requested_instruments == [
        None,
        Instrument("RELIANCE", Exchange.NSE, name="Reliance Industries Limited"),
    ]
