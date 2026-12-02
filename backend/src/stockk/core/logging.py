from __future__ import annotations

import logging
import sys
from typing import TextIO

import structlog
from structlog.stdlib import ProcessorFormatter
from structlog.typing import Processor

from stockk.core.config import Settings


class _StructuredStreamHandler(logging.StreamHandler[TextIO]):
    pass


def configure_logging(settings: Settings) -> None:
    shared_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso", utc=True, key="timestamp"),
    ]
    renderer = (
        structlog.processors.JSONRenderer()
        if settings.log_format == "json"
        else structlog.dev.ConsoleRenderer(colors=False)
    )

    structlog.configure(
        processors=[
            *shared_processors,
            ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    formatter_processors: list[Processor] = [
        structlog.processors.format_exc_info,
        ProcessorFormatter.remove_processors_meta,
        renderer,
    ]
    formatter = ProcessorFormatter(
        foreign_pre_chain=shared_processors,
        processors=formatter_processors,
    )
    root_logger = logging.getLogger()
    stockk_handlers = [
        handler for handler in root_logger.handlers if isinstance(handler, _StructuredStreamHandler)
    ]
    handler = stockk_handlers[0] if stockk_handlers else _StructuredStreamHandler()
    for duplicate in stockk_handlers[1:]:
        root_logger.removeHandler(duplicate)
        duplicate.close()
    handler.setFormatter(formatter)
    handler.stream = sys.stderr
    if handler not in root_logger.handlers:
        root_logger.addHandler(handler)
    for existing_handler in root_logger.handlers:
        if existing_handler is not handler:
            existing_handler.setFormatter(formatter)
    root_logger.setLevel(settings.log_level.upper())

    for logger_name in ("uvicorn", "uvicorn.error", "fastapi"):
        logger = logging.getLogger(logger_name)
        logger.handlers.clear()
        logger.propagate = True
        logger.setLevel(settings.log_level.upper())
    access_logger = logging.getLogger("uvicorn.access")
    access_logger.handlers.clear()
    access_logger.propagate = True
    access_logger.setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
