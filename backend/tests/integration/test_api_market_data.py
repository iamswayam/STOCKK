from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from httpx import AsyncClient

from stockk.application.errors import (
    ExternalServiceUnavailableError,
    NotFoundError,
    ProviderRateLimitedError,
)
from stockk.application.ports.market_data import Sourced
from stockk.bootstrap.app import create_app
from stockk.core.config import Settings
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.domain.market.price_bar import PriceBar
from stockk.domain.market.quote import Quote

NOW = datetime(2026, 12, 2, 10, 0, tzinfo=UTC)
INSTRUMENT = Instrument("RELIANCE", Exchange.NSE)
SOURCE = SourceRef("fake-provider", "https://example.test/source")


class FakeMarketDataProvider:
    name = "fake-provider"

    def __init__(self) -> None:
        self.fail_quote: Exception | None = None

    async def get_quote(self, instrument: Instrument) -> Sourced[Quote]:
        if self.fail_quote is not None:
            raise self.fail_quote
        value = Quote(instrument, Decimal("123.4500"), Decimal("120.00"), 500, NOW)
        return Sourced(value, SOURCE, NOW, False)

    async def get_price_history(
        self, instrument: Instrument, start: date, end: date
    ) -> Sourced[tuple[PriceBar, ...]]:
        value = PriceBar(
            instrument,
            date(2026, 12, 1),
            Decimal("120.00"),
            Decimal("130.00"),
            Decimal("115.00"),
            Decimal("123.4500"),
            500,
        )
        return Sourced((value,), SOURCE, NOW, False)


def build_client(provider: FakeMarketDataProvider) -> AsyncClient:
    from httpx import ASGITransport

    app = create_app(
        Settings(environment="test"),
        market_data_provider=provider,
        readiness_probes=(),
    )
    return AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://testserver",
    )


@pytest.mark.anyio
async def test_quote_and_history_endpoints_serialize_market_values_as_strings() -> None:
    async with build_client(FakeMarketDataProvider()) as client:
        quote_response = await client.get(
            "/api/v1/instruments/NSE/RELIANCE/quote",
            headers={"X-Request-ID": "market-quote-123"},
        )
        history_response = await client.get(
            "/api/v1/instruments/NSE/RELIANCE/history",
            params={"start": "2026-12-01", "end": "2026-12-02"},
            headers={"X-Request-ID": "market-history-123"},
        )

    assert quote_response.status_code == 200
    assert quote_response.headers["x-request-id"] == "market-quote-123"
    quote_data = quote_response.json()
    assert quote_data["price"] == "123.4500"
    assert quote_data["change"] == "3.4500"
    assert quote_data["change_percent"] == "2.87500"
    assert quote_data["evidence"]["source_provider"] == "fake-provider"
    assert quote_data["evidence"]["retrieved_at"] == "2026-12-02T10:00:00Z"

    assert history_response.status_code == 200
    assert history_response.headers["x-request-id"] == "market-history-123"
    assert history_response.json()["bars"][0]["close"] == "123.4500"


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("failure", "status", "code"),
    [
        (NotFoundError(), 404, "not_found"),
        (ExternalServiceUnavailableError(), 503, "external_service_unavailable"),
        (ProviderRateLimitedError(), 503, "provider_rate_limited"),
    ],
)
async def test_market_data_errors_use_problem_responses(
    failure: Exception, status: int, code: str
) -> None:
    provider = FakeMarketDataProvider()
    provider.fail_quote = failure
    async with build_client(provider) as client:
        response = await client.get("/api/v1/instruments/NSE/RELIANCE/quote")

    assert response.status_code == status
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.headers["x-request-id"] == response.json()["request_id"]
    assert response.json()["code"] == code
    assert response.json()["request_id"]
    assert "private" not in response.text


@pytest.mark.anyio
async def test_market_data_invalid_symbol_is_422() -> None:
    async with build_client(FakeMarketDataProvider()) as client:
        response = await client.get("/api/v1/instruments/NSE/%20/quote")
        invalid_exchange = await client.get("/api/v1/instruments/NYSE/RELIANCE/quote")

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_value"
    assert invalid_exchange.status_code == 422
    assert invalid_exchange.json()["code"] == "request_validation_error"
