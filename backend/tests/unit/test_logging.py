import json
import logging
import re
import sys
from io import StringIO

import pytest
import structlog

from stockk.core.config import Settings
from stockk.core.context import bind_request_id, clear_request_context
from stockk.core.logging import configure_logging


def test_json_logging_contains_standard_fields_and_request_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stream = StringIO()
    monkeypatch.setattr(sys, "stderr", stream)
    configure_logging(Settings(environment="test"))
    bind_request_id("request-123456")
    try:
        structlog.get_logger("unit-test").info("structured event")
    finally:
        clear_request_context()

    record = json.loads(stream.getvalue())

    assert record["event"] == "structured event"
    assert record["level"] == "info"
    assert record["logger"] == "unit-test"
    assert record["request_id"] == "request-123456"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T[^ ]+(?:\+00:00|Z)", record["timestamp"])


def test_configure_logging_is_idempotent(monkeypatch: pytest.MonkeyPatch) -> None:
    stream = StringIO()
    monkeypatch.setattr(sys, "stderr", stream)
    settings = Settings(environment="test")

    configure_logging(settings)
    configure_logging(settings)
    structlog.get_logger("unit-test").info("single event")

    records = stream.getvalue().splitlines()
    assert len(records) == 1
    assert json.loads(records[0])["event"] == "single event"


@pytest.mark.parametrize("logger_name", ["uvicorn.error", "fastapi"])
def test_standard_library_logs_use_structured_renderer(
    monkeypatch: pytest.MonkeyPatch,
    logger_name: str,
) -> None:
    stream = StringIO()
    monkeypatch.setattr(sys, "stderr", stream)
    configure_logging(Settings(environment="test"))

    logging.getLogger(logger_name).warning("server warning")

    record = json.loads(stream.getvalue())
    assert record["event"] == "server warning"
    assert record["level"] == "warning"
    assert record["logger"] == logger_name
