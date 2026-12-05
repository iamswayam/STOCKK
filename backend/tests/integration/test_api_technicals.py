from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient

from stockk.application.errors import NotFoundError
from stockk.application.ports.market_data import Sourced
from stockk.bootstrap.app import create_app
from stockk.core.config import Settings
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.instrument import Instrument
from stockk.domain.market.price_bar import PriceBar
from stockk.domain.market.quote import Quote

NOW = datetime(2026, 12, 5, 0, 0, tzinfo=UTC)
SOURCE = SourceRef("synthetic", "https://example.test/market-data")


class FakeMarketDataProvider:
    name = "synthetic"

    def __init__(self) -> None:
        self.fail_history = False

    async def get_quote(self, instrument: Instrument) -> Sourced[Quote]:
        raise NotImplementedError

    async def get_price_history(
        self, instrument: Instrument, start: date, end: date
    ) -> Sourced[tuple[PriceBar, ...]]:
        if self.fail_history:
            raise NotFoundError()
        bars = tuple(
            PriceBar(
                instrument,
                date(2026, 1, 1) + timedelta(days=index),
                Decimal(98 + index),
                Decimal(102 + index),
                Decimal(97 + index),
                Decimal(100 + index),
                1000,
            )
            for index in range(40)
        )
        return Sourced(bars, SOURCE, NOW, True)


def build_client(provider: FakeMarketDataProvider) -> AsyncClient:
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
async def test_technicals_route_serializes_indicator_values_and_metadata() -> None:
    async with build_client(FakeMarketDataProvider()) as client:
        response = await client.get("/api/v1/instruments/NSE/RELIANCE/technicals")

    assert response.status_code == 200
    data = response.json()
    assert data["trend"]["sma20"]["value"] == "129.50"
    assert data["trend"]["sma20"]["evidence_id"].startswith("ev_")
    assert data["momentum"]["rsi14"]["value"] == "100.00"
    assert data["volatility"]["atr14"]["value"] == "5.00"
    assert data["bars_used"] == 40
    assert data["from_cache"] is True
    assert data["source_provider"] == "synthetic"


@pytest.mark.anyio
async def test_technicals_route_preserves_not_found_mapping() -> None:
    provider = FakeMarketDataProvider()
    provider.fail_history = True
    async with build_client(provider) as client:
        response = await client.get("/api/v1/instruments/NSE/UNKNOWN/technicals")

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"
