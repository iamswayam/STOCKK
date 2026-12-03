from __future__ import annotations

import os
from typing import Any

from pydantic import SecretStr

from stockk.core.config import Settings


def create_client(settings: Settings) -> Any:
    os.environ["NEO_LOG_FILE_ENABLED"] = "false"
    os.environ["NEO_LOG_FILE_LEVEL"] = "NOLOG"
    os.environ["NEO_LOG_LEVEL"] = "NOLOG"

    from neo_api_client.logger import setup_logging
    from neo_api_client.neo_api import NeoAPI

    setup_logging(level="NOLOG", file_enabled=False, file_level="NOLOG")
    consumer_key = _credential(settings.kotak_consumer_key, "KOTAK_CONSUMER_KEY")
    client = NeoAPI(consumer_key=consumer_key, environment="prod")
    client.configuration.consumer_key = consumer_key
    return client


def login(client: Any, settings: Settings) -> None:
    import pyotp

    try:
        response = client.totp_login(
            mobile_number=_credential(settings.kotak_mobile_number, "KOTAK_MOBILE_NUMBER"),
            ucc=_credential(settings.kotak_ucc, "KOTAK_UCC"),
            totp=pyotp.TOTP(_credential(settings.kotak_totp_secret, "KOTAK_TOTP_SECRET")).now(),
        )
        _ensure_success(response)
        response = client.totp_validate(mpin=_credential(settings.kotak_mpin, "KOTAK_MPIN"))
        _ensure_success(response)
    except Exception:
        message = "Kotak authentication failed; check the configured credentials."
        raise RuntimeError(message) from None


def _credential(value: SecretStr | None, name: str) -> str:
    if value is None or not value.get_secret_value().strip():
        raise RuntimeError(f"Missing broker credential variable: {name}.")
    return value.get_secret_value()


def _ensure_success(response: object) -> None:
    if not isinstance(response, dict) or "error" in response or "Error" in response:
        raise RuntimeError("Kotak authentication failed.")
