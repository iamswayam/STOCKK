import pytest
from httpx import AsyncClient


@pytest.mark.anyio
async def test_health_endpoint_returns_healthy_status(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


@pytest.mark.anyio
async def test_ready_endpoint_checks_the_local_market_data_cache(client: AsyncClient) -> None:
    response = await client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "checks": {"market_data_cache": "ok"},
    }
