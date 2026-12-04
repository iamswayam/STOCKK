from __future__ import annotations

import json
import os
import re
import socket
import threading
import time
from collections.abc import Callable, Iterable, Mapping
from typing import Any, Literal, cast
from urllib.parse import quote

import httpx
import requests
from pydantic import SecretStr

from stockk.core.config import Settings

KotakStage = Literal["login_totp", "login_validate", "scrip_master", "websocket_connect"]
StageCallback = Callable[[KotakStage, str | None], None]

_LOGIN_URL_TOTP = "https://mis.kotaksecurities.com/login/1.0/tradeApiLogin"
_LOGIN_URL_VALIDATE = "https://mis.kotaksecurities.com/login/1.0/tradeApiValidate"
_NEO_FIN_KEY = "neotradeapi"
_LOGIN_WINDOW_SECONDS = 600
_LOGIN_CYCLE_LOCK = threading.Lock()
_LAST_LOGIN_CYCLE_AT: float | None = None
_LAST_LOGIN_CYCLE_ID: object | None = None
_CREDENTIAL_ERROR = re.compile(
    r"\b(?:invalid|wrong|expired)\s+(?:totp|otp|mpin|credentials?)\b"
    r"|\b(?:totp|otp|mpin|credentials?)\s+(?:is\s+)?(?:invalid|wrong|expired)\b"
    r"|\blocked(?:\s+account)?\b",
    re.IGNORECASE,
)
_SENSITIVE_ASSIGNMENT = re.compile(
    r"""(?i)(["']?(?:authorization|auth|consumer[_-]?key|mobile(?:number|_number)?|ucc|mpin|totp|otp|secret|password|access[_-]?token|view[_-]?token|edit[_-]?token|token|sid|rid)["']?\s*[:=]\s*["']?)([^"',\s;}\]]+)"""
)
_PHONE_NUMBER = re.compile(r"(?<!\d)(?:\+?91[\s.-]?)?[6-9]\d{9}(?!\d)")
_BEARER_TOKEN = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/-]+=*")
_JWT = re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}(?:\.[A-Za-z0-9_-]+)?")
_RETRYABLE_EXCEPTION_NAMES = {
    "ConnectError",
    "ConnectTimeout",
    "ConnectionClosed",
    "ConnectionClosedError",
    "ConnectionError",
    "NetworkError",
    "ReadTimeout",
    "RemoteProtocolError",
    "Timeout",
    "TimeoutError",
}


class KotakStageError(Exception):
    def __init__(
        self,
        stage: KotakStage,
        reason: str,
        *,
        credential_error: bool,
        retryable: bool,
    ) -> None:
        self.stage = stage
        self.reason = reason
        self.credential_error = credential_error
        self.retryable = retryable and not credential_error
        super().__init__(reason)


class _BrokerResponseError(Exception):
    pass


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


def login(
    client: Any,
    settings: Settings,
    *,
    cycle_id: object | None = None,
    stage_callback: StageCallback | None = None,
) -> None:
    _claim_login_cycle(cycle_id)
    import pyotp

    totp = ""
    try:
        totp = pyotp.TOTP(_credential(settings.kotak_totp_secret, "KOTAK_TOTP_SECRET")).now()
        response = client.totp_login(
            mobile_number=_credential(settings.kotak_mobile_number, "KOTAK_MOBILE_NUMBER"),
            ucc=_credential(settings.kotak_ucc, "KOTAK_UCC"),
            totp=totp,
        )
        _require_response_data(response)
    except Exception as exc:
        failure = make_stage_failure(
            "login_totp",
            exc,
            settings,
            client=client,
            otp=totp,
            response=locals().get("response", exc_response(exc)),
            additional_secrets=_response_session_secrets(
                locals().get("response", exc_response(exc))
            ),
        )
        _notify_stage(stage_callback, failure.stage, failure.reason)
        raise failure from None
    _notify_stage(stage_callback, "login_totp", None)

    try:
        response = client.totp_validate(mpin=_credential(settings.kotak_mpin, "KOTAK_MPIN"))
        _require_response_data(response)
    except Exception as exc:
        failure = make_stage_failure(
            "login_validate",
            exc,
            settings,
            client=client,
            response=exc_response(exc),
            additional_secrets=_response_session_secrets(exc_response(exc)),
        )
        _notify_stage(stage_callback, failure.stage, failure.reason)
        raise failure from None
    _notify_stage(stage_callback, "login_validate", None)


def login_niftybot(
    settings: Settings,
    *,
    cycle_id: object | None = None,
    stage_callback: StageCallback | None = None,
) -> None:
    _claim_login_cycle(cycle_id)
    import pyotp

    otp = ""
    try:
        otp = pyotp.TOTP(_credential(settings.kotak_totp_secret, "KOTAK_TOTP_SECRET")).now()
        response = requests.post(
            _LOGIN_URL_TOTP,
            headers={
                "Authorization": _credential(settings.kotak_consumer_key, "KOTAK_CONSUMER_KEY"),
                "neo-fin-key": _NEO_FIN_KEY,
                "Content-Type": "application/json",
            },
            json={
                "mobileNumber": _credential(settings.kotak_mobile_number, "KOTAK_MOBILE_NUMBER"),
                "ucc": _credential(settings.kotak_ucc, "KOTAK_UCC"),
                "totp": otp,
            },
            timeout=15,
        )
        response_body = _response_body(response)
        if response.status_code >= 400:
            raise _BrokerResponseError()
        data = _require_session(
            response_body.get("data") if isinstance(response_body, Mapping) else None
        )
    except Exception as exc:
        failure = make_stage_failure(
            "login_totp",
            exc,
            settings,
            otp=otp,
            response=locals().get("response"),
            response_body=locals().get("response_body"),
            additional_secrets=_response_session_secrets(locals().get("response_body")),
        )
        _notify_stage(stage_callback, failure.stage, failure.reason)
        raise failure from None
    _notify_stage(stage_callback, "login_totp", None)

    try:
        response = requests.post(
            _LOGIN_URL_VALIDATE,
            headers={
                "Authorization": _credential(settings.kotak_consumer_key, "KOTAK_CONSUMER_KEY"),
                "neo-fin-key": _NEO_FIN_KEY,
                "sid": str(data["sid"]),
                "Auth": str(data["token"]),
                "Content-Type": "application/json",
            },
            json={"mpin": _credential(settings.kotak_mpin, "KOTAK_MPIN")},
            timeout=15,
        )
        response_body = _response_body(response)
        if response.status_code >= 400:
            raise _BrokerResponseError()
        validated = response_body.get("data") if isinstance(response_body, Mapping) else None
        _require_session(validated)
    except Exception as exc:
        failure = make_stage_failure(
            "login_validate",
            exc,
            settings,
            otp=otp,
            response=locals().get("response"),
            response_body=locals().get("response_body"),
            additional_secrets=(
                *_response_session_secrets(locals().get("response_body")),
                str(data["token"]),
                str(data["sid"]),
            ),
        )
        _notify_stage(stage_callback, failure.stage, failure.reason)
        raise failure from None
    _notify_stage(stage_callback, "login_validate", None)


def make_stage_failure(
    stage: KotakStage,
    error: BaseException,
    settings: Settings,
    *,
    client: Any | None = None,
    otp: str | None = None,
    response: object | None = None,
    response_body: object | None = None,
    additional_secrets: Iterable[str] = (),
) -> KotakStageError:
    status = _http_status(response) or _http_status(error)
    payload = response_body if response_body is not None else _response_body(response)
    if payload is None:
        payload = _response_body(exc_response(error))
    broker_code, broker_message = _broker_details(payload)
    if broker_message is None:
        broker_message = _broker_details(error)[1]
    if broker_message is None:
        broker_message = _exception_message(error)

    raw_context = " ".join(part for part in (str(broker_code or ""), broker_message) if part)
    credential_error = status in (401, 403) or str(broker_code or "") in {"401", "403"}
    credential_error = credential_error or _CREDENTIAL_ERROR.search(raw_context) is not None
    retryable = (status is not None and status >= 500) or _has_retryable_cause(error)

    reason_parts = [_root_exception_name(error)]
    if status is not None:
        reason_parts.append(f"HTTP {status}")
    if broker_code:
        reason_parts.append(f"broker_code={broker_code}")
    if broker_message:
        reason_parts.append(f"message={broker_message}")
    reason = sanitize_error_text(
        "; ".join(reason_parts),
        (
            *_settings_secrets(settings),
            *_client_secrets(client),
            *_response_session_secrets(payload),
            *_response_session_secrets(error),
            *additional_secrets,
            *((otp,) if otp else ()),
        ),
    )[:200]
    return KotakStageError(
        stage,
        reason,
        credential_error=credential_error,
        retryable=retryable,
    )


def sanitize_error_text(text: str, secrets: Iterable[str]) -> str:
    sanitized = text
    values = {value for value in secrets if value}
    for secret in sorted(values, key=len, reverse=True):
        if secret.isalnum():
            pattern = re.compile(
                rf"(?<![A-Za-z0-9]){re.escape(secret)}(?![A-Za-z0-9])",
                re.IGNORECASE,
            )
        else:
            pattern = re.compile(re.escape(secret), re.IGNORECASE)
        sanitized = pattern.sub("[redacted]", sanitized)
        encoded = quote(secret, safe="")
        if encoded != secret:
            sanitized = re.sub(re.escape(encoded), "[redacted]", sanitized, flags=re.IGNORECASE)
    sanitized = _SENSITIVE_ASSIGNMENT.sub(r"\1[redacted]", sanitized)
    sanitized = _PHONE_NUMBER.sub("[redacted]", sanitized)
    sanitized = _BEARER_TOKEN.sub("Bearer [redacted]", sanitized)
    return _JWT.sub("[redacted]", sanitized)


def _claim_login_cycle(cycle_id: object | None) -> None:
    global _LAST_LOGIN_CYCLE_AT, _LAST_LOGIN_CYCLE_ID
    identity = cycle_id if cycle_id is not None else object()
    with _LOGIN_CYCLE_LOCK:
        now = time.monotonic()
        if identity is _LAST_LOGIN_CYCLE_ID:
            return
        if _LAST_LOGIN_CYCLE_AT is not None and now - _LAST_LOGIN_CYCLE_AT < _LOGIN_WINDOW_SECONDS:
            raise KotakStageError(
                "login_totp",
                "LoginCooldownError; a new login cycle is limited to once per 10 minutes.",
                credential_error=False,
                retryable=False,
            )
        _LAST_LOGIN_CYCLE_AT = now
        _LAST_LOGIN_CYCLE_ID = identity


def _require_response_data(response: object) -> None:
    if not isinstance(response, Mapping) or not _has_session(response.get("data")):
        raise _BrokerResponseError()


def _has_session(data: object) -> bool:
    return (
        isinstance(data, Mapping)
        and isinstance(data.get("token"), str)
        and bool(data.get("token"))
        and isinstance(data.get("sid"), str)
        and bool(data.get("sid"))
    )


def _require_session(data: object) -> Mapping[str, object]:
    if not _has_session(data) or not isinstance(data, Mapping):
        raise _BrokerResponseError()
    return data


def _response_body(response: object | None) -> object | None:
    if response is None:
        return None
    if isinstance(response, Mapping):
        return response
    json_method = getattr(response, "json", None)
    if callable(json_method):
        try:
            return cast(object, json_method())
        except (ValueError, json.JSONDecodeError):
            text = getattr(response, "text", None)
            return cast(object, text) if text is not None else None
    return None


def _response_session_secrets(response: object | None) -> tuple[str, ...]:
    payload = _response_body(response)
    if payload is None and isinstance(response, BaseException):
        payload = _response_body(exc_response(response))
    values: list[str] = []
    secret_fields = {"auth", "access_token", "edit_token", "view_token", "token", "sid", "rid"}
    pending: list[tuple[object, int]] = [(payload, 0)]
    seen: set[int] = set()
    while pending:
        current, depth = pending.pop()
        if current is None or depth > 4 or id(current) in seen:
            continue
        seen.add(id(current))
        if isinstance(current, Mapping):
            for key, value in current.items():
                if (
                    str(key).casefold().replace("-", "_") in secret_fields
                    and isinstance(value, str)
                    and value
                ):
                    values.append(value)
                if isinstance(value, (Mapping, list, tuple)):
                    pending.append((value, depth + 1))
        elif isinstance(current, (list, tuple)):
            pending.extend((value, depth + 1) for value in current)
    return tuple(values)


def _http_status(value: object | None) -> int | None:
    current = value
    seen: set[int] = set()
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if isinstance(current, Mapping):
            for key in ("status_code", "statusCode", "http_status"):
                status = current.get(key)
                if isinstance(status, int):
                    return status
            current = current.get("error") or current.get("Error")
            continue
        for name in ("status_code", "status"):
            status = getattr(current, name, None)
            if isinstance(status, int):
                return status
        response = getattr(current, "response", None)
        if response is not None:
            response_status = getattr(response, "status_code", None)
            if isinstance(response_status, int):
                return response_status
        current = (
            getattr(current, "__cause__", None) or getattr(current, "__context__", None) or response
        )
    return None


def _broker_details(value: object | None, depth: int = 0) -> tuple[str | None, str | None]:
    if depth > 3 or value is None:
        return None, None
    if isinstance(value, BaseException):
        response = _response_body(exc_response(value))
        code, message = _broker_details(response, depth + 1)
        return code, message or str(value) or type(value).__name__
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return None, value
        return _broker_details(parsed, depth + 1)
    if isinstance(value, Mapping):
        code = next(
            (
                str(value[key])
                for key in ("errorCode", "error_code", "code")
                if value.get(key) is not None
            ),
            None,
        )
        message = next(
            (
                str(value[key])
                for key in ("errorMessage", "error_message", "message", "description", "reason")
                if isinstance(value.get(key), str)
            ),
            None,
        )
        if message is None and isinstance(value.get("Error"), str):
            message = str(value["Error"])
        if message is None and isinstance(value.get("error"), str):
            message = str(value["error"])
        for key in ("error", "Error", "errors", "data", "body", "response_body"):
            nested = value.get(key)
            if nested is None or nested is value:
                continue
            nested_code, nested_message = _broker_details(nested, depth + 1)
            code = code or nested_code
            message = message or nested_message
            if code and message:
                break
        return code, message
    if isinstance(value, (list, tuple)):
        for entry in value[:3]:
            code, message = _broker_details(entry, depth + 1)
            if code or message:
                return code, message
    return None, None


def _has_retryable_cause(error: object | None) -> bool:
    current = error
    seen: set[int] = set()
    while isinstance(current, BaseException) and id(current) not in seen:
        seen.add(id(current))
        if _http_status(current) in (401, 403):
            return False
        if isinstance(
            current,
            (
                httpx.TransportError,
                requests.exceptions.ConnectionError,
                requests.exceptions.Timeout,
                socket.gaierror,
                socket.timeout,
                ConnectionError,
                TimeoutError,
            ),
        ):
            return True
        if type(current).__name__ in _RETRYABLE_EXCEPTION_NAMES:
            return True
        current = current.__cause__ or current.__context__
    return False


def exc_response(error: BaseException) -> object | None:
    current: BaseException | None = error
    seen: set[int] = set()
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        for name in ("response", "response_body", "body"):
            value = getattr(current, name, None)
            if value is not None:
                return cast(object, value)
        current = current.__cause__ or current.__context__
    return None


def _exception_message(error: BaseException) -> str:
    current: BaseException | None = error
    seen: set[int] = set()
    fallback = type(error).__name__
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        response = _response_body(exc_response(current))
        _, message = _broker_details(response) if response is not None else (None, None)
        if message:
            return message
        text = str(current)
        if text:
            fallback = text
        current = current.__cause__ or current.__context__
    return fallback


def _root_exception_name(error: BaseException) -> str:
    current: BaseException | None = error
    seen: set[int] = set()
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        cause = current.__cause__ or current.__context__
        if cause is None:
            return type(current).__name__
        current = cause
    return type(error).__name__


def _settings_secrets(settings: Settings) -> tuple[str, ...]:
    values = (
        settings.kotak_consumer_key,
        settings.kotak_mobile_number,
        settings.kotak_ucc,
        settings.kotak_mpin,
        settings.kotak_totp_secret,
    )
    return tuple(value.get_secret_value() for value in values if value is not None)


def _client_secrets(client: Any | None) -> tuple[str, ...]:
    configuration = getattr(client, "configuration", None)
    if configuration is None:
        return ()
    names = (
        "consumer_key",
        "view_token",
        "edit_token",
        "sid",
        "edit_sid",
        "edit_rid",
        "ucc",
    )
    return tuple(
        value for name in names if isinstance((value := getattr(configuration, name, None)), str)
    )


def _credential(value: SecretStr | None, name: str) -> str:
    if value is None or not value.get_secret_value().strip():
        raise RuntimeError(f"Missing broker credential variable: {name}.")
    return value.get_secret_value()


def _notify_stage(
    callback: StageCallback | None,
    stage: KotakStage,
    reason: str | None = None,
) -> None:
    if callback is not None:
        callback(stage, reason)
