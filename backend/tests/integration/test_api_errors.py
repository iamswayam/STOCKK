import json
import sys
from io import StringIO

import pytest
from fastapi import FastAPI, HTTPException
from httpx import AsyncClient

from stockk.application.errors import ExternalServiceUnavailableError, NotFoundError
from stockk.core.config import Settings
from stockk.core.logging import configure_logging
from stockk.domain.errors import DomainError


def add_error_routes(app: FastAPI) -> None:
    @app.get("/errors/domain")
    async def raise_domain_error() -> None:
        raise DomainError()

    @app.get("/errors/not-found")
    async def raise_not_found_error() -> None:
        raise NotFoundError()

    @app.get("/errors/external")
    async def raise_external_error() -> None:
        raise ExternalServiceUnavailableError()

    @app.get("/errors/validation")
    async def validation_error(value: int) -> dict[str, int]:
        return {"value": value}

    @app.get("/errors/http")
    async def raise_http_error() -> None:
        raise HTTPException(status_code=418, detail="private http detail")

    @app.get("/errors/http-unknown-status")
    async def raise_unknown_status_error() -> None:
        raise HTTPException(status_code=599, detail="private custom status detail")

    @app.get("/errors/unhandled")
    async def raise_unhandled_error() -> None:
        raise RuntimeError("private exception details")


@pytest.mark.anyio
async def test_errors_use_problem_details_and_request_id(
    app: FastAPI,
    client: AsyncClient,
) -> None:
    add_error_routes(app)
    cases = (
        ("/errors/domain", 422, "domain_error", "The request violates a domain rule."),
        ("/errors/not-found", 404, "not_found", "The requested resource was not found."),
        (
            "/errors/external",
            503,
            "external_service_unavailable",
            "An external service is temporarily unavailable.",
        ),
        (
            "/errors/validation?value=not-an-integer",
            422,
            "request_validation_error",
            None,
        ),
        ("/errors/http", 418, "http_418", "I'm a Teapot"),
        ("/errors/http-unknown-status", 599, "http_599", "HTTP error"),
        ("/route-that-does-not-exist", 404, "http_404", "Not Found"),
    )

    for path, status, code, detail in cases:
        response = await client.get(path, headers={"X-Request-ID": "error-123456"})

        assert response.status_code == status
        assert response.headers["content-type"].startswith("application/problem+json")
        assert response.headers["x-request-id"] == "error-123456"
        assert response.json()["type"] == "about:blank"
        assert response.json()["status"] == status
        assert response.json()["instance"] == path.split("?", maxsplit=1)[0]
        assert response.json()["request_id"] == "error-123456"
        assert response.json()["code"] == code
        if detail is not None:
            assert response.json()["detail"] == detail
        if code == "http_418":
            assert "private http detail" not in response.text
        if code == "http_599":
            assert "private custom status detail" not in response.text

    validation_detail = (await client.get("/errors/validation?value=not-an-integer")).json()[
        "detail"
    ]
    assert "value" in validation_detail
    assert "not-an-integer" not in validation_detail


@pytest.mark.anyio
async def test_unhandled_error_is_generic_but_logged_with_request_id(
    app: FastAPI,
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stream = StringIO()
    monkeypatch.setattr(sys, "stderr", stream)
    configure_logging(Settings(environment="test"))
    add_error_routes(app)
    response = await client.get(
        "/errors/unhandled",
        headers={"X-Request-ID": "crash-123456"},
    )

    assert response.status_code == 500
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.headers["x-request-id"] == "crash-123456"
    assert response.json()["detail"] == "An unexpected error occurred."
    assert response.json()["request_id"] == "crash-123456"
    assert "private exception details" not in response.text

    log_records = [json.loads(line) for line in stream.getvalue().splitlines()]
    exception_record = next(
        record for record in log_records if record["event"] == "Unhandled API exception"
    )
    assert exception_record["request_id"] == "crash-123456"
    assert "private exception details" in exception_record["exception"]
