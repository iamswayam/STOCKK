import json
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient

from stockk.bootstrap.app import create_app
from stockk.core.config import Settings
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.domain.market.live_tick import LiveTick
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
