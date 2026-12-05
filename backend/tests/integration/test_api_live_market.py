import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr

from stockk.bootstrap.app import create_app
from stockk.core.config import Settings
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.domain.market.live_tick import LiveTick
from stockk.infrastructure.kotak.auth import make_stage_failure
from stockk.infrastructure.kotak.feed import KotakLiveFeed
from stockk.infrastructure.kotak.scrip_master import KotakScripMaster
from stockk.interfaces.api.routers.live_market import (
    format_heartbeat,
    format_sse,
    format_tick_event,
)

INSTRUMENT = Instrument("RELIANCE", Exchange.NSE, "Reliance Industries")


class FakeDirectory:
    def search(self, query: str, limit: int) -> tuple[Instrument, ...]:
        normalized = query.casefold()
        return tuple(
            instrument
            for instrument in (INSTRUMENT,)
            if normalized in instrument.symbol.casefold()
            or normalized in (instrument.name or "").casefold()
        )[:limit]


def test_sse_tick_status_and_heartbeat_formatting() -> None:
    tick = LiveTick(
        INSTRUMENT,
        Decimal("100.16"),
        Decimal("100"),
        Decimal("99"),
        Decimal("101"),
        Decimal("98"),
        12,
        datetime(2026, 12, 3, 10, 0, tzinfo=UTC),
    )

    tick_event = format_tick_event(tick, source="kotak-neo", delayed=False)
    status_event = format_sse("status", {"mode": "live", "state": "connected"})

    assert tick_event.startswith("event: tick\ndata: ")
    assert json.loads(tick_event.split("data: ", maxsplit=1)[1])["price"] == "100.16"
    assert json.loads(tick_event.split("data: ", maxsplit=1)[1])["source"] == "kotak-neo"
    assert status_event.startswith("event: status\ndata: ")
    assert format_heartbeat() == ": heartbeat\n\n"


def test_sse_rounds_change_percent_to_two_places_half_even() -> None:
    tick = LiveTick(
        INSTRUMENT,
        Decimal("100.03743355543909560530059145018"),
        Decimal("100"),
        Decimal("100"),
        Decimal("101"),
        Decimal("99"),
        12,
        datetime(2026, 12, 3, 10, 0, tzinfo=UTC),
    )

    event = format_tick_event(tick, source="yfinance", delayed=True)
    data = json.loads(event.split("data: ", maxsplit=1)[1])

    assert data["change_percent"] == "0.04"


@pytest.mark.anyio
async def test_stream_rejects_more_than_thirty_symbols_with_problem_response() -> None:
    app = create_app(
        Settings(environment="test"),
        instrument_directory=FakeDirectory(),
    )
    symbols = ",".join(["NSE:RELIANCE"] * 31)
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/api/v1/stream", params={"symbols": symbols})

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == "http_422"


@pytest.mark.anyio
async def test_broker_status_includes_sanitized_failure_details(tmp_path: Path) -> None:
    settings = Settings(
        environment="test",
        broker_enabled=True,
        kotak_consumer_key=SecretStr("consumer-key"),
        kotak_mobile_number=SecretStr("+919876543210"),
        kotak_ucc=SecretStr("ucc"),
        kotak_mpin=SecretStr("123456"),
        kotak_totp_secret=SecretStr("JBSWY3DPEHPK3PXP"),
        market_data_cache_path=tmp_path / "market-data.sqlite",
        kotak_scrip_cache_path=tmp_path / "kotak",
    )
    feed = KotakLiveFeed(settings, KotakScripMaster(tmp_path / "kotak"))
    session_token = "sensitive-session-token"
    failure = make_stage_failure(
        "login_validate",
        RuntimeError(f"request failed access_token={session_token}"),
        settings,
    )
    feed._record_failure(failure, 1)
    app = create_app(settings, live_feed=feed)

    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/api/v1/broker/status")

    assert response.status_code == 200
    assert response.json()["last_error_stage"] == "login_validate"
    assert "request failed" in response.json()["last_error_reason"]
    assert session_token not in response.text
