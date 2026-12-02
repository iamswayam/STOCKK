from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from stockk.domain.errors import InvalidValueError
from stockk.domain.market.instrument import Instrument
from stockk.domain.validation import require_date, require_decimal, require_utc

_METRIC_FIELDS = (
    "market_cap",
    "pe_ratio",
    "pb_ratio",
    "eps",
    "dividend_yield",
    "roe",
    "debt_to_equity",
    "revenue",
    "net_income",
)


@dataclass(frozen=True, slots=True)
class FundamentalsSnapshot:
    instrument: Instrument
    as_of: datetime
    period_end: date | None
    market_cap: Decimal | None
    pe_ratio: Decimal | None
    pb_ratio: Decimal | None
    eps: Decimal | None
    dividend_yield: Decimal | None
    roe: Decimal | None
    debt_to_equity: Decimal | None
    revenue: Decimal | None
    net_income: Decimal | None

    def __post_init__(self) -> None:
        object.__setattr__(self, "as_of", require_utc(self.as_of, "as_of"))
        if self.period_end is not None:
            require_date(self.period_end, "period_end")
        if not isinstance(self.instrument, Instrument):
            raise InvalidValueError("instrument must be an Instrument.")
        for field in _METRIC_FIELDS:
            value = getattr(self, field)
            if value is not None:
                require_decimal(value, field)
        if all(getattr(self, field) is None for field in _METRIC_FIELDS):
            raise InvalidValueError("at least one fundamentals metric must be present.")

    @property
    def missing_fields(self) -> tuple[str, ...]:
        return tuple(field for field in _METRIC_FIELDS if getattr(self, field) is None)
