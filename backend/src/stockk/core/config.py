from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="STOCKK_",
        env_file=BACKEND_ENV_FILE,
        extra="ignore",
        frozen=True,
    )

    app_name: str = "STOCKK"
    environment: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"
    log_format: Literal["json", "console"] = "console"
    market_data_cache_path: Path = Path(".cache/stockk/market_data.sqlite")
    quote_ttl_seconds: int = Field(default=60, gt=0)
    history_ttl_seconds: int = Field(default=21600, gt=0)
    fundamentals_ttl_seconds: int = Field(default=86400, gt=0)
    news_ttl_seconds: int = Field(default=900, gt=0)
    news_source: Literal["gdelt", "rss", "none"] = "gdelt"
    news_feed_urls: tuple[str, ...] = ()
    news_http_timeout_seconds: int = Field(default=10, gt=0)
    news_max_items: int = Field(default=50, ge=1, le=50)
    news_user_agent: str = "STOCKK/0.1.0 (+https://github.com/iamswayam/STOCKK)"
    gemini_api_key: SecretStr | None = Field(default=None, validation_alias="GEMINI_API_KEY")
    groq_api_key: SecretStr | None = Field(default=None, validation_alias="GROQ_API_KEY")
    gemini_model: str = Field(default="gemini-3.5-flash-lite", validation_alias="GEMINI_MODEL")
    groq_model: str = Field(default="openai/gpt-oss-120b", validation_alias="GROQ_MODEL")
    llm_primary_provider: Literal["gemini", "groq"] = Field(
        default="gemini", validation_alias="LLM_PRIMARY_PROVIDER"
    )
    llm_fallback_provider: Literal["gemini", "groq"] = Field(
        default="groq", validation_alias="LLM_FALLBACK_PROVIDER"
    )
    agent_enabled: bool = True
    agent_max_model_calls: int = Field(default=4, ge=1)
    agent_max_tool_calls: int = Field(default=6, ge=1)
    agent_timeout_seconds: int = Field(default=45, gt=0)
    gemini_daily_limit: int = Field(default=500, gt=0)
    groq_daily_limit: int = Field(default=1000, gt=0)
    agent_cache_seconds: int = Field(default=600, gt=0)
    provider_min_interval_seconds: float = Field(default=1.0, ge=0)
    provider_max_retries: int = Field(default=2, ge=0)
    provider_cooldown_seconds: int = Field(default=60, gt=0)
    broker_enabled: bool = False
    kotak_consumer_key: SecretStr | None = Field(
        default=None, validation_alias="KOTAK_CONSUMER_KEY"
    )
    kotak_mobile_number: SecretStr | None = Field(
        default=None, validation_alias="KOTAK_MOBILE_NUMBER"
    )
    kotak_ucc: SecretStr | None = Field(default=None, validation_alias="KOTAK_UCC")
    kotak_mpin: SecretStr | None = Field(default=None, validation_alias="KOTAK_MPIN")
    kotak_totp_secret: SecretStr | None = Field(default=None, validation_alias="KOTAK_TOTP_SECRET")
    kotak_scrip_cache_path: Path = Path(__file__).resolve().parents[3] / ".cache/stockk/kotak"

    @field_validator("news_feed_urls")
    @classmethod
    def validate_news_feed_urls(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        for url in value:
            parsed = urlsplit(url)
            if (
                url != url.strip()
                or parsed.scheme.lower() not in {"http", "https"}
                or not parsed.hostname
            ):
                raise ValueError("news feed URLs must use http or https and include a host.")
        return value

    @field_validator("llm_primary_provider", "llm_fallback_provider", mode="before")
    @classmethod
    def normalize_llm_provider_name(cls, value: object) -> object:
        return "gemini" if value == "google" else value

    @model_validator(mode="before")
    @classmethod
    def set_default_log_format(cls, values: object) -> object:
        if isinstance(values, dict) and "log_format" not in values:
            environment = values.get("environment", "development")
            return {
                **values,
                "log_format": "console" if environment == "development" else "json",
            }
        return values

    @model_validator(mode="after")
    def validate_broker_credentials(self) -> Settings:
        if not self.broker_enabled:
            return self
        fields = (
            ("KOTAK_CONSUMER_KEY", self.kotak_consumer_key),
            ("KOTAK_MOBILE_NUMBER", self.kotak_mobile_number),
            ("KOTAK_UCC", self.kotak_ucc),
            ("KOTAK_MPIN", self.kotak_mpin),
            ("KOTAK_TOTP_SECRET", self.kotak_totp_secret),
        )
        missing = [
            name for name, value in fields if value is None or not value.get_secret_value().strip()
        ]
        if missing:
            raise ValueError(f"Missing broker credential variables: {', '.join(missing)}.")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
