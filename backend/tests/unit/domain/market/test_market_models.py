from dataclasses import FrozenInstanceError
from datetime import UTC, date, datetime, timedelta, timezone, tzinfo
from decimal import Decimal

import pytest

from stockk.domain.errors import DomainError, EvidenceIntegrityError, InvalidValueError
from stockk.domain.market.fundamentals import FundamentalsSnapshot
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.domain.market.price_bar import PriceBar
from stockk.domain.market.quote import Quote
from stockk.domain.validation import (
    require_date,
    require_decimal,
    require_non_empty,
    require_positive,
    require_utc,
)

D = Decimal
NOW = datetime(2026, 12, 3, 0, 0, tzinfo=UTC)
STOCK = Instrument(" reliance ", Exchange.NSE, isin="INE002A01018")


class MissingOffset(tzinfo):
    def utcoffset(self, dt: datetime | None) -> timedelta | None:
        return None

    def dst(self, dt: datetime | None) -> timedelta | None:
        return None

    def tzname(self, dt: datetime | None) -> str | None:
        return "missing"


def quote(**changes: object) -> Quote:
    values: dict[str, object] = {
        "instrument": STOCK,
        "price": D("101.25"),
        "previous_close": D("100"),
        "volume": 4,
        "as_of": NOW,
    }
    values.update(changes)
    return Quote(**values)  # type: ignore[arg-type]


def price_bar(**changes: object) -> PriceBar:
    values: dict[str, object] = {
        "instrument": STOCK,
        "trading_date": date(2026, 12, 2),
        "open": D("10"),
        "high": D("12"),
        "low": D("9"),
        "close": D("11"),
        "volume": 0,
    }
    values.update(changes)
    return PriceBar(**values)  # type: ignore[arg-type]


def fundamentals(**changes: object) -> FundamentalsSnapshot:
    values: dict[str, object] = {
        "instrument": STOCK,
        "as_of": NOW,
        "period_end": date(2026, 9, 30),
        "market_cap": D("1000"),
        "pe_ratio": None,
        "pb_ratio": None,
        "eps": None,
        "dividend_yield": None,
        "roe": None,
        "debt_to_equity": None,
        "revenue": None,
        "net_income": None,
    }
    values.update(changes)
    return FundamentalsSnapshot(**values)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("value", "expected"),
    [(" reliance ", "RELIANCE"), ("tcs", "TCS"), ("B H E L", None)],
)
def test_instrument_symbol_normalization_and_whitespace(value: str, expected: str | None) -> None:
    if expected is None:
        with pytest.raises(InvalidValueError, match="whitespace"):
            Instrument(value, Exchange.BSE)
    else:
        instrument = Instrument(value, Exchange.NSE)
        assert instrument.symbol == expected


@pytest.mark.parametrize("symbol", ["", "  ", "\t"])
def test_instrument_rejects_empty_symbol(symbol: str) -> None:
    with pytest.raises(InvalidValueError, match="symbol"):
        Instrument(symbol, Exchange.NSE)


def test_instrument_rejects_invalid_exchange() -> None:
    with pytest.raises(InvalidValueError, match="exchange"):
        Instrument("ABC", "NSE")  # type: ignore[arg-type]


@pytest.mark.parametrize("isin", ["US0378331005", "INE002A0101", "ine002a01018"])
def test_instrument_rejects_invalid_isin(isin: str) -> None:
    with pytest.raises(InvalidValueError, match="isin"):
        Instrument("ABC", Exchange.NSE, isin=isin)


def test_instrument_key_exchange_hash_and_immutability() -> None:
    instrument = Instrument("tcs", Exchange.BSE)
    assert instrument.key == "BSE:TCS"
    assert len({instrument, Instrument("TCS", Exchange.BSE)}) == 1
    with pytest.raises(FrozenInstanceError):
        instrument.symbol = "INFY"  # type: ignore[misc]


def test_instrument_rejects_non_string_isin() -> None:
    with pytest.raises(InvalidValueError, match="isin"):
        Instrument("ABC", Exchange.NSE, isin=123)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("value", "message"),
    [
        (NOW.replace(tzinfo=None), "timezone-aware"),
        (NOW.replace(tzinfo=timezone(timedelta(hours=5, minutes=30))), "UTC offset"),
        (NOW.replace(tzinfo=MissingOffset()), "timezone-aware"),
        ("not a datetime", "datetime"),
    ],
)
def test_require_utc_rejects_invalid_datetimes(value: object, message: str) -> None:
    with pytest.raises(InvalidValueError, match=message):
        require_utc(value, "stamp")  # type: ignore[arg-type]


def test_require_utc_normalizes_zero_offset() -> None:
    zero_offset = NOW.replace(tzinfo=timezone(timedelta(0), "zero"))
    assert require_utc(zero_offset, "stamp").tzinfo is UTC


def test_domain_errors_expose_stable_codes_and_safe_messages() -> None:
    invalid = InvalidValueError()
    integrity = EvidenceIntegrityError()
    base = DomainError()
    assert (invalid.code, invalid.message) == ("invalid_value", "A domain value is invalid.")
    assert integrity.code == "evidence_integrity_error"
    assert integrity.message == "The research report has invalid evidence references."
    assert base.code == "domain_error"
    assert base.message == "The request violates a domain rule."


@pytest.mark.parametrize("value", [D("1.2"), D("0"), -1])
def test_require_decimal_accepts_only_finite_decimal(value: object) -> None:
    if isinstance(value, Decimal) and value.is_finite():
        assert require_decimal(value, "metric") == value
    else:
        with pytest.raises(InvalidValueError, match="Decimal"):
            require_decimal(value, "metric")


@pytest.mark.parametrize("value", [True, 1.5, D("NaN"), D("Infinity")])
def test_require_decimal_rejects_bool_float_and_nonfinite(value: object) -> None:
    with pytest.raises(InvalidValueError):
        require_decimal(value, "metric")


def test_require_positive_and_non_empty() -> None:
    assert require_positive(D("2"), "value") == D("2")
    with pytest.raises(InvalidValueError, match="greater than zero"):
        require_positive(D("0"), "value")
    assert require_non_empty(" value ", "value") == "value"
    for invalid in ("", "  ", None):
        with pytest.raises(InvalidValueError, match="non-empty"):
            require_non_empty(invalid, "value")  # type: ignore[arg-type]


def test_require_date_rejects_datetime_and_other_types() -> None:
    assert require_date(date(2026, 1, 1), "period") == date(2026, 1, 1)
    with pytest.raises(InvalidValueError, match="date"):
        require_date(datetime(2026, 1, 1, tzinfo=UTC), "period")
    with pytest.raises(InvalidValueError, match="date"):
        require_date("2026-01-01", "period")  # type: ignore[arg-type]


def test_quote_properties_and_value_semantics() -> None:
    value = quote()
    assert value.change == D("1.25")
    assert value.change_percent == D("1.25")
    assert value in {value}
    with pytest.raises(FrozenInstanceError):
        value.volume = 10  # type: ignore[misc]


def test_quote_normalizes_zero_offset_to_utc() -> None:
    quote_with_zero_offset = quote(as_of=NOW.replace(tzinfo=timezone(timedelta(0), "zero")))
    assert quote_with_zero_offset.as_of.tzinfo is UTC


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("price", 1.0, "Decimal"),
        ("previous_close", True, "Decimal"),
        ("price", D("0"), "greater than zero"),
        ("previous_close", D("-1"), "greater than zero"),
        ("volume", True, "non-negative integer"),
        ("volume", -1, "non-negative integer"),
        ("volume", 1.2, "non-negative integer"),
        ("instrument", "RELIANCE", "Instrument"),
        ("as_of", NOW.replace(tzinfo=None), "timezone-aware"),
    ],
)
def test_quote_rejects_invalid_fields(field: str, value: object, message: str) -> None:
    with pytest.raises(InvalidValueError, match=message):
        quote(**{field: value})


def test_price_bar_valid_and_hashable() -> None:
    bar = price_bar()
    assert bar in {bar}


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("open", 10.0, "Decimal"),
        ("open", D("0"), "greater than zero"),
        ("low", D("11"), "low <= open"),
        ("high", D("9"), "low <= open"),
        ("close", D("13"), "low <= close"),
        ("close", D("8"), "low <= close"),
        ("volume", True, "non-negative integer"),
        ("volume", -1, "non-negative integer"),
        ("trading_date", datetime(2026, 12, 2, tzinfo=UTC), "date"),
        ("instrument", "ABC", "Instrument"),
    ],
)
def test_price_bar_rejects_invalid_fields(field: str, value: object, message: str) -> None:
    with pytest.raises(InvalidValueError, match=message):
        price_bar(**{field: value})


def test_fundamentals_missing_metrics_and_hashability() -> None:
    snapshot = fundamentals()
    assert snapshot.missing_fields == (
        "pe_ratio",
        "pb_ratio",
        "eps",
        "dividend_yield",
        "roe",
        "debt_to_equity",
        "revenue",
        "net_income",
    )
    assert snapshot in {snapshot}


def test_fundamentals_accepts_missing_period_end() -> None:
    assert fundamentals(period_end=None).period_end is None


@pytest.mark.parametrize(
    "metric",
    [
        "market_cap",
        "pe_ratio",
        "pb_ratio",
        "eps",
        "dividend_yield",
        "roe",
        "debt_to_equity",
        "revenue",
        "net_income",
    ],
)
def test_fundamentals_rejects_non_decimal_metrics(metric: str) -> None:
    with pytest.raises(InvalidValueError, match="Decimal"):
        fundamentals(**{metric: 1.5})


def test_fundamentals_rejects_empty_or_invalid_metrics_and_dates() -> None:
    fields = {
        "market_cap": None,
        "pe_ratio": None,
        "pb_ratio": None,
        "eps": None,
        "dividend_yield": None,
        "roe": None,
        "debt_to_equity": None,
        "revenue": None,
        "net_income": None,
    }
    with pytest.raises(InvalidValueError, match="at least one"):
        fundamentals(**fields)
    with pytest.raises(InvalidValueError, match="Decimal"):
        fundamentals(market_cap=1.5)
    with pytest.raises(InvalidValueError, match="date"):
        fundamentals(period_end=datetime(2026, 9, 30, tzinfo=UTC))
    with pytest.raises(InvalidValueError, match="timezone-aware"):
        fundamentals(as_of=NOW.replace(tzinfo=None))
    with pytest.raises(InvalidValueError, match="Instrument"):
        fundamentals(instrument="ABC")
