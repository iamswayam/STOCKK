from __future__ import annotations

import re
from http import HTTPStatus

import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from stockk.application.errors import (
    AgentBusyError,
    ExternalServiceUnavailableError,
    LlmUnavailableError,
    NotFoundError,
)
from stockk.domain.errors import DomainError

_VALID_FIELD = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]{0,63}\Z")
_VALIDATION_SOURCES = {"body", "query", "path", "header", "cookie"}


def _request_id(request: Request) -> str:
    state = request.scope.get("state", {})
    request_id = state.get("request_id")
    return request_id if isinstance(request_id, str) else "unavailable"


def _problem_response(
    request: Request,
    *,
    status: int,
    title: str,
    detail: str,
    code: str,
) -> JSONResponse:
    request_id = _request_id(request)
    return JSONResponse(
        status_code=status,
        media_type="application/problem+json",
        headers={"X-Request-ID": request_id},
        content={
            "type": "about:blank",
            "title": title,
            "status": status,
            "detail": detail,
            "instance": request.url.path,
            "request_id": request_id,
            "code": code,
        },
    )


def _validation_detail(exc: RequestValidationError) -> str:
    fields: set[str] = set()
    for error in exc.errors():
        location = error.get("loc", ())
        if not isinstance(location, (tuple, list)):
            continue
        candidates = [
            part for part in location if isinstance(part, str) and part not in _VALIDATION_SOURCES
        ]
        field = candidates[-1] if candidates else "request"
        fields.add(field if _VALID_FIELD.fullmatch(field) else "request")
    if not fields:
        return "The request contains invalid fields."
    summary = ", ".join(sorted(fields)[:8])
    return f"Invalid request fields: {summary}."


def _http_title(status: int) -> str:
    try:
        return HTTPStatus(status).phrase
    except ValueError:
        return "HTTP error"


async def handle_domain_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, DomainError):
        raise TypeError("Domain error handler received an unexpected exception.")
    return _problem_response(
        request,
        status=422,
        title=HTTPStatus.UNPROCESSABLE_ENTITY.phrase,
        detail=exc.message,
        code=exc.code,
    )


async def handle_not_found_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, NotFoundError):
        raise TypeError("Not-found handler received an unexpected exception.")
    return _problem_response(
        request,
        status=404,
        title=HTTPStatus.NOT_FOUND.phrase,
        detail=exc.message,
        code=exc.code,
    )


async def handle_external_service_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, ExternalServiceUnavailableError):
        raise TypeError("External-service handler received an unexpected exception.")
    detail = exc.message
    if isinstance(exc, LlmUnavailableError) and exc.missing_keys:
        detail = f"Missing language model API key(s): {', '.join(exc.missing_keys)}."
    return _problem_response(
        request,
        status=503,
        title=HTTPStatus.SERVICE_UNAVAILABLE.phrase,
        detail=detail,
        code=exc.code,
    )


async def handle_agent_busy_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, AgentBusyError):
        raise TypeError("Agent-busy handler received an unexpected exception.")
    return _problem_response(
        request,
        status=429,
        title=HTTPStatus.TOO_MANY_REQUESTS.phrase,
        detail="Agent is busy",
        code="agent_busy",
    )


async def handle_validation_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):
        raise TypeError("Validation handler received an unexpected exception.")
    return _problem_response(
        request,
        status=422,
        title=HTTPStatus.UNPROCESSABLE_ENTITY.phrase,
        detail=_validation_detail(exc),
        code="request_validation_error",
    )


async def handle_http_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, StarletteHTTPException):
        raise TypeError("HTTP handler received an unexpected exception.")
    title = _http_title(exc.status_code)
    return _problem_response(
        request,
        status=exc.status_code,
        title=title,
        detail=title,
        code=f"http_{exc.status_code}",
    )


async def handle_unhandled_exception(request: Request, exc: Exception) -> JSONResponse:
    structlog.get_logger(__name__).exception(
        "Unhandled API exception",
        error_type=type(exc).__name__,
        request_id=_request_id(request),
    )
    return _problem_response(
        request,
        status=500,
        title=HTTPStatus.INTERNAL_SERVER_ERROR.phrase,
        detail="An unexpected error occurred.",
        code="internal_error",
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, handle_domain_error)
    app.add_exception_handler(NotFoundError, handle_not_found_error)
    app.add_exception_handler(ExternalServiceUnavailableError, handle_external_service_error)
    app.add_exception_handler(AgentBusyError, handle_agent_busy_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(StarletteHTTPException, handle_http_error)
    app.add_exception_handler(Exception, handle_unhandled_exception)
