import pytest
from fastapi import FastAPI
from httpx import AsyncClient


class FailingProbe:
    name = "database"

    async def check(self) -> None:
        raise RuntimeError("private database connection details")


class PassingProbe:
    name = "market_data"

    async def check(self) -> None:
        return None


@pytest.mark.anyio
async def test_failing_probe_returns_503_without_exception_text(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    app.state.readiness_probes = (FailingProbe(),)

    response = await client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "checks": {"database": "fail"},
    }
    assert "private database connection details" not in response.text


@pytest.mark.anyio
async def test_passing_probe_returns_200(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    app.state.readiness_probes = (PassingProbe(),)

    response = await client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "checks": {"market_data": "ok"},
    }
