from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from stockk.domain.errors import InvalidValueError
from stockk.domain.market.instrument import Instrument
from stockk.domain.validation import require_decimal, require_positive, require_utc


@dataclass(frozen=True, slots=True)
class LiveTick:
    """A live quote; change_percent is measured in percentage points."""

    instrument: Instrument
    price: Decimal
    previous_close: Decimal
    open: Decimal
    high: Decimal
    low: Decimal
    volume: int
    as_of: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.instrument, Instrument):
            raise InvalidValueError("instrument must be an Instrument.")
        for field in ("price", "previous_close", "open", "high", "low"):
            value = getattr(self, field)
            require_decimal(value, field)
            require_positive(value, field)
        if isinstance(self.volume, bool) or not isinstance(self.volume, int) or self.volume < 0:
            raise InvalidValueError("volume must be a non-negative integer.")
        object.__setattr__(self, "as_of", require_utc(self.as_of, "as_of"))

    @property
    def change(self) -> Decimal:
        return self.price - self.previous_close

    @property
    def change_percent(self) -> Decimal:
        return self.change / self.previous_close * Decimal(100)
