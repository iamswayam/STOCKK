from collections.abc import Iterator
from pathlib import Path
from typing import Literal

import pytest
from pydantic import ValidationError

from stockk.core.config import Settings, get_settings


@pytest.fixture(autouse=True)
def clear_settings_cache(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    for name in (
        "STOCKK_APP_NAME",
        "STOCKK_ENVIRONMENT",
        "STOCKK_LOG_LEVEL",
        "STOCKK_LOG_FORMAT",
        "STOCKK_MARKET_DATA_CACHE_PATH",
        "STOCKK_QUOTE_TTL_SECONDS",
        "STOCKK_HISTORY_TTL_SECONDS",
        "STOCKK_FUNDAMENTALS_TTL_SECONDS",
        "STOCKK_NEWS_TTL_SECONDS",
        "STOCKK_NEWS_SOURCE",
        "STOCKK_NEWS_FEED_URLS",
        "STOCKK_NEWS_HTTP_TIMEOUT_SECONDS",
        "STOCKK_NEWS_MAX_ITEMS",
        "STOCKK_NEWS_USER_AGENT",
        "STOCKK_AGENT_ENABLED",
        "STOCKK_AGENT_MAX_MODEL_CALLS",
        "STOCKK_AGENT_MAX_TOOL_CALLS",
        "STOCKK_AGENT_TIMEOUT_SECONDS",
        "STOCKK_GEMINI_DAILY_LIMIT",
        "STOCKK_GROQ_DAILY_LIMIT",
        "STOCKK_AGENT_CACHE_SECONDS",
        "GEMINI_API_KEY",
        "GROQ_API_KEY",
        "GEMINI_MODEL",
        "GROQ_MODEL",
        "LLM_PRIMARY_PROVIDER",
        "LLM_FALLBACK_PROVIDER",
        "STOCKK_PROVIDER_MIN_INTERVAL_SECONDS",
        "STOCKK_PROVIDER_MAX_RETRIES",
        "STOCKK_PROVIDER_COOLDOWN_SECONDS",
        "STOCKK_BROKER_ENABLED",
        "KOTAK_CONSUMER_KEY",
        "KOTAK_MOBILE_NUMBER",
        "KOTAK_UCC",
        "KOTAK_MPIN",
        "KOTAK_TOTP_SECRET",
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
    assert settings.fundamentals_ttl_seconds == 86400
    assert settings.news_ttl_seconds == 900
    assert settings.news_source == "gdelt"
    assert settings.news_feed_urls == ()
    assert settings.news_http_timeout_seconds == 10
    assert settings.news_max_items == 50
    assert settings.news_user_agent.startswith("STOCKK/")
    assert settings.provider_min_interval_seconds == 1.0
    assert settings.provider_max_retries == 2
    assert settings.provider_cooldown_seconds == 60
    assert settings.broker_enabled is False


def test_environment_variables_override_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STOCKK_APP_NAME", "Research API")
    monkeypatch.setenv("STOCKK_ENVIRONMENT", "production")
    monkeypatch.setenv("STOCKK_LOG_LEVEL", "WARNING")
    monkeypatch.setenv("STOCKK_LOG_FORMAT", "json")
    monkeypatch.setenv("STOCKK_NEWS_SOURCE", "rss")

    settings = get_settings()

    assert settings.app_name == "Research API"
    assert settings.environment == "production"
    assert settings.log_level == "WARNING"
    assert settings.log_format == "json"
    assert settings.news_source == "rss"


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


def test_news_feed_urls_load_from_json_environment_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "STOCKK_NEWS_FEED_URLS",
        '["https://example.com/feed.xml","http://example.test/rss"]',
    )

    assert get_settings().news_feed_urls == (
        "https://example.com/feed.xml",
        "http://example.test/rss",
    )


def test_disabled_broker_requires_no_credentials() -> None:
    settings = Settings(_env_file=None)  # type: ignore[call-arg]

    assert settings.broker_enabled is False
    assert settings.kotak_consumer_key is None


def test_llm_settings_read_exact_environment_aliases(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    monkeypatch.setenv("GROQ_API_KEY", "groq-secret")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-custom")
    monkeypatch.setenv("GROQ_MODEL", "groq-custom")
    monkeypatch.setenv("LLM_PRIMARY_PROVIDER", "groq")
    monkeypatch.setenv("LLM_FALLBACK_PROVIDER", "gemini")
    monkeypatch.setenv("STOCKK_AGENT_MAX_MODEL_CALLS", "3")

    settings = Settings(_env_file=None)  # type: ignore[call-arg]

    assert settings.gemini_api_key is not None
    assert settings.gemini_api_key.get_secret_value() == "gemini-secret"
    assert settings.groq_api_key is not None
    assert settings.groq_api_key.get_secret_value() == "groq-secret"
    assert settings.gemini_model == "gemini-custom"
    assert settings.groq_model == "groq-custom"
    assert settings.llm_primary_provider == "groq"
    assert settings.llm_fallback_provider == "gemini"
    assert settings.agent_max_model_calls == 3


def test_legacy_google_provider_name_maps_to_gemini() -> None:
    settings = Settings.model_validate({"llm_primary_provider": "google"})

    assert settings.llm_primary_provider == "gemini"


def test_enabled_broker_reports_missing_credential_names() -> None:
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None, broker_enabled=True)  # type: ignore[call-arg]

    message = str(error.value)
    assert "KOTAK_CONSUMER_KEY" in message
    assert "KOTAK_TOTP_SECRET" in message


@pytest.mark.parametrize(
    "values",
    [
        {"news_feed_urls": ("file:///tmp/feed.xml",)},
        {"news_feed_urls": ("https:///missing-host",)},
        {"fundamentals_ttl_seconds": 0},
        {"news_ttl_seconds": 0},
        {"news_http_timeout_seconds": 0},
        {"news_max_items": 51},
        {"news_source": "google-news"},
    ],
)
def test_news_settings_reject_invalid_values(values: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        Settings.model_validate(values)
