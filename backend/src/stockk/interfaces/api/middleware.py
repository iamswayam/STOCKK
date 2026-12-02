from __future__ import annotations

import re
from time import perf_counter
from typing import cast
from uuid import uuid4

import structlog
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from stockk.core.context import bind_request_id, clear_request_context

_REQUEST_ID = re.compile(r"[A-Za-z0-9._-]{8,64}\Z")


def _request_id(scope: Scope) -> str:
    headers = cast(list[tuple[bytes, bytes]], scope.get("headers", []))
    for name, value in headers:
        if name.lower() == b"x-request-id":
            try:
                candidate = value.decode("ascii")
            except UnicodeDecodeError:
                break
            if _REQUEST_ID.fullmatch(candidate):
                return candidate
            break
    return uuid4().hex


class RequestIDMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = _request_id(scope)
        state = scope.get("state")
        if not isinstance(state, dict):
            state = {}
        state["request_id"] = request_id
        scope["state"] = state

        clear_request_context()
        bind_request_id(request_id)
        status_code = 500
        started_at = perf_counter()

        async def send_with_request_id(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                headers = [
                    (name, value)
                    for name, value in message.get("headers", [])
                    if name.lower() != b"x-request-id"
                ]
                headers.append((b"x-request-id", request_id.encode("ascii")))
                message = {**message, "headers": headers}
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        finally:
            try:
                duration_ms = (perf_counter() - started_at) * 1000
                structlog.get_logger("stockk.access").info(
                    "HTTP request",
                    method=scope["method"],
                    path=scope["path"],
                    status=status_code,
                    duration_ms=round(duration_ms, 2),
                    request_id=request_id,
                )
            finally:
                clear_request_context()
