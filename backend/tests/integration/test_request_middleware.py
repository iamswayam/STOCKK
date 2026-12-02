import json
import re
import sys
from io import StringIO

import pytest
from httpx import AsyncClient

from stockk.core.config import Settings
from stockk.core.logging import configure_logging


@pytest.mark.anyio
async def test_request_id_is_generated_and_access_log_omits_query(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stream = StringIO()
    monkeypatch.setattr(sys, "stderr", stream)
    configure_logging(Settings(environment="test"))
    response = await client.get("/health?token=private")
    request_id = response.headers["x-request-id"]

    assert re.fullmatch(r"[0-9a-f]{32}", request_id)
    access_logs = [json.loads(line) for line in stream.getvalue().splitlines() if line.strip()]
    access_logs = [record for record in access_logs if record["event"] == "HTTP request"]
    assert len(access_logs) == 1
    assert access_logs[0]["method"] == "GET"
    assert access_logs[0]["path"] == "/health"
    assert access_logs[0]["status"] == 200
    assert access_logs[0]["request_id"] == request_id
    assert "token" not in access_logs[0]["path"]


@pytest.mark.anyio
async def test_valid_inbound_request_id_is_echoed(client: AsyncClient) -> None:
    response = await client.get(
        "/health",
        headers={"X-Request-ID": "client.ID_123"},
    )

    assert response.headers["x-request-id"] == "client.ID_123"


@pytest.mark.anyio
async def test_invalid_inbound_request_id_is_replaced(client: AsyncClient) -> None:
    response = await client.get("/health", headers={"X-Request-ID": "short"})

    request_id = response.headers["x-request-id"]
    assert request_id != "short"
    assert re.fullmatch(r"[0-9a-f]{32}", request_id)
