from collections.abc import Iterator
from pathlib import Path
from typing import Literal

import pytest
from pydantic import ValidationError

from stockk.core.config import Settings, get_settings


@pytest.fixture(autouse=True)
def clear_settings_cache(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    for name in (
        "STOCKK_APP_NAME",
        "STOCKK_ENVIRONMENT",
        "STOCKK_LOG_LEVEL",
        "STOCKK_LOG_FORMAT",
        "STOCKK_MARKET_DATA_CACHE_PATH",
        "STOCKK_QUOTE_TTL_SECONDS",
        "STOCKK_HISTORY_TTL_SECONDS",
        "STOCKK_PROVIDER_MIN_INTERVAL_SECONDS",
        "STOCKK_PROVIDER_MAX_RETRIES",
        "STOCKK_PROVIDER_COOLDOWN_SECONDS",
    ):
        monkeypatch.delenv(name, raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_settings_defaults() -> None:
    settings = Settings(_env_file=None)  # type: ignore[call-arg]

    assert settings.app_name == "STOCKK"
    assert settings.environment == "development"
    assert settings.log_level == "INFO"
    assert settings.log_format == "console"
    assert settings.market_data_cache_path == Path(".cache/stockk/market_data.sqlite")
    assert settings.quote_ttl_seconds == 60
    assert settings.history_ttl_seconds == 21600
    assert settings.provider_min_interval_seconds == 1.0
    assert settings.provider_max_retries == 2
    assert settings.provider_cooldown_seconds == 60


def test_environment_variables_override_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STOCKK_APP_NAME", "Research API")
    monkeypatch.setenv("STOCKK_ENVIRONMENT", "production")
    monkeypatch.setenv("STOCKK_LOG_LEVEL", "WARNING")
    monkeypatch.setenv("STOCKK_LOG_FORMAT", "json")

    settings = get_settings()

    assert settings.app_name == "Research API"
    assert settings.environment == "production"
    assert settings.log_level == "WARNING"
    assert settings.log_format == "json"


def test_get_settings_returns_cached_instance(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STOCKK_APP_NAME", "First")
    first = get_settings()

    monkeypatch.setenv("STOCKK_APP_NAME", "Second")

    assert get_settings() is first
    assert get_settings().app_name == "First"


def test_invalid_environment_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STOCKK_ENVIRONMENT", "staging")

    with pytest.raises(ValidationError):
        get_settings()


@pytest.mark.parametrize(
    ("environment", "expected_format"),
    [
        ("development", "console"),
        ("test", "json"),
        ("production", "json"),
    ],
)
def test_log_format_default_depends_on_environment(
    environment: Literal["development", "test", "production"],
    expected_format: str,
) -> None:
    settings = Settings(_env_file=None, environment=environment)  # type: ignore[call-arg]

    assert settings.log_format == expected_format


def test_explicit_log_format_overrides_environment_default() -> None:
    settings = Settings(  # type: ignore[call-arg]
        _env_file=None,
        environment="production",
        log_format="console",
    )

    assert settings.log_format == "console"


def test_settings_are_immutable() -> None:
    settings = Settings(_env_file=None)  # type: ignore[call-arg]

    with pytest.raises(ValidationError):
        settings.app_name = "Changed"
