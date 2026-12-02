from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from stockk.domain.errors import InvalidValueError
from stockk.domain.market.instrument import Instrument
from stockk.domain.validation import (
    require_date,
    require_decimal,
    require_positive,
)


@dataclass(frozen=True, slots=True)
class PriceBar:
    instrument: Instrument
    trading_date: date
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int

    def __post_init__(self) -> None:
        require_date(self.trading_date, "trading_date")
        for field in ("open", "high", "low", "close"):
            require_decimal(getattr(self, field), field)
            require_positive(getattr(self, field), field)
        if self.low > self.open or self.open > self.high:
            raise InvalidValueError("prices must satisfy low <= open <= high.")
        if self.low > self.close or self.close > self.high:
            raise InvalidValueError("prices must satisfy low <= close <= high.")
        if isinstance(self.volume, bool) or not isinstance(self.volume, int) or self.volume < 0:
            raise InvalidValueError("volume must be a non-negative integer.")
        if not isinstance(self.instrument, Instrument):
            raise InvalidValueError("instrument must be an Instrument.")
