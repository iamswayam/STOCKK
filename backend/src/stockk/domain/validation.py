from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from stockk.domain.errors import InvalidValueError


def require_utc(value: datetime, field: str) -> datetime:
    if not isinstance(value, datetime):
        raise InvalidValueError(f"{field} must be a timezone-aware UTC datetime.")
    if value.tzinfo is None or value.utcoffset() is None:
        raise InvalidValueError(f"{field} must be timezone-aware UTC.")
    if value.utcoffset() != timedelta(0):
        raise InvalidValueError(f"{field} must use the UTC offset.")
    return value.astimezone(UTC)


def require_decimal(value: object, field: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, Decimal):
        raise InvalidValueError(f"{field} must be a Decimal.")
    if not value.is_finite():
        raise InvalidValueError(f"{field} must be a finite Decimal.")
    return value


def require_positive(value: Decimal, field: str) -> Decimal:
    if value <= 0:
        raise InvalidValueError(f"{field} must be greater than zero.")
    return value


def require_non_empty(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise InvalidValueError(f"{field} must be a non-empty string.")
    return value.strip()


def require_date(value: date, field: str) -> date:
    if not isinstance(value, date) or isinstance(value, datetime):
        raise InvalidValueError(f"{field} must be a date.")
    return value
