from structlog.contextvars import bind_contextvars, clear_contextvars


def bind_request_id(request_id: str) -> None:
    bind_contextvars(request_id=request_id)


def clear_request_context() -> None:
    clear_contextvars()
