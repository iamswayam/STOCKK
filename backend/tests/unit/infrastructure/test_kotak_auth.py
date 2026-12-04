from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest
from pydantic import SecretStr

import stockk.infrastructure.kotak.auth as auth
import stockk.infrastructure.kotak.feed as feed_module
from stockk.core.config import Settings
from stockk.infrastructure.kotak.auth import KotakStageError, sanitize_error_text
from stockk.infrastructure.kotak.feed import KotakLiveFeed


def _settings() -> Settings:
    return Settings(
        environment="test",
        broker_enabled=True,
        kotak_consumer_key=SecretStr("consumer-key-value"),
        kotak_mobile_number=SecretStr("+919876543210"),
        kotak_ucc=SecretStr("ucc-value"),
        kotak_mpin=SecretStr("432198"),
        kotak_totp_secret=SecretStr("JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"),
    )


def test_sanitizer_removes_every_credential_and_session_value() -> None:
    secrets = (
        "consumer-key-value",
        "+919876543210",
        "ucc-value",
        "432198",
        "JBSWY3DPEHPK3PXP",
        "session-token-value",
    )
    message = (
        "consumer_key=consumer-key-value mobile_number=+919876543210 ucc=ucc-value "
        "mpin=432198 totp=JBSWY3DPEHPK3PXP access_token=session-token-value"
    )

    sanitized = sanitize_error_text(message, secrets)
    issued_token = "response-session-token-value"
    failure = auth.make_stage_failure(
        "login_validate",
        RuntimeError("broker response rejected"),
        _settings(),
        response_body={
            "errorMessage": f"Invalid session token {issued_token}",
            "data": {"token": issued_token},
        },
    )

    assert all(secret not in sanitized for secret in secrets)
    assert issued_token not in failure.reason


@pytest.mark.anyio
async def test_credential_failure_stops_after_one_login_attempt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(auth, "_LAST_LOGIN_CYCLE_AT", None)
    monkeypatch.setattr(auth, "_LAST_LOGIN_CYCLE_ID", None)
    totp_login_calls = 0
    validation_calls = 0

    class Directory:
        def refresh_if_needed(self, client: object) -> None:
            return None

    class Client:
        configuration = SimpleNamespace()

        def totp_login(self, **_: str) -> dict[str, object]:
            nonlocal totp_login_calls
            totp_login_calls += 1
            return {"data": {"token": "token", "sid": "sid"}}

        def totp_validate(self, *, mpin: str) -> dict[str, object]:
            nonlocal validation_calls
            validation_calls += 1
            raise RuntimeError("invalid MPIN")

    monkeypatch.setattr(feed_module, "create_client", lambda _: Client())
    feed = KotakLiveFeed(_settings(), Directory())  # type: ignore[arg-type]

    await feed._run()

    assert totp_login_calls == 1
    assert validation_calls == 1
    assert feed.status == "failed"
    assert feed.last_error_stage == "login_validate"
    assert "invalid MPIN" in (feed.last_error_reason or "")
    with pytest.raises(KotakStageError):
        auth._claim_login_cycle(object())


@pytest.mark.anyio
async def test_network_failure_retries_three_times_and_records_stage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Directory:
        def refresh_if_needed(self, client: object) -> None:
            return None

    class Client:
        def create_websocket(self) -> None:
            raise ConnectionError("network unavailable")

    async def no_wait(_: float) -> None:
        return None

    login_calls = 0

    def successful_login(*_: object, **__: object) -> None:
        nonlocal login_calls
        login_calls += 1

    monkeypatch.setattr(feed_module, "create_client", lambda _: Client())
    monkeypatch.setattr(feed_module, "login", successful_login)
    monkeypatch.setattr(asyncio, "sleep", no_wait)
    monkeypatch.setattr(auth, "_LAST_LOGIN_CYCLE_AT", None)
    monkeypatch.setattr(auth, "_LAST_LOGIN_CYCLE_ID", None)
    feed = KotakLiveFeed(_settings(), Directory())  # type: ignore[arg-type]

    await feed._run()

    assert login_calls == 3
    assert feed.status == "failed"
    assert feed.last_error_stage == "websocket_connect"
    assert "network unavailable" in (feed.last_error_reason or "")
