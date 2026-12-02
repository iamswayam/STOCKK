from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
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
    provider_min_interval_seconds: float = Field(default=1.0, ge=0)
    provider_max_retries: int = Field(default=2, ge=0)
    provider_cooldown_seconds: int = Field(default=60, gt=0)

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


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
