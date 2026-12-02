from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from stockk.domain.errors import InvalidValueError
from stockk.domain.market.instrument import Instrument
from stockk.domain.validation import require_decimal, require_positive, require_utc


@dataclass(frozen=True, slots=True)
class Quote:
    instrument: Instrument
    price: Decimal
    previous_close: Decimal
    volume: int
    as_of: datetime

    def __post_init__(self) -> None:
        require_decimal(self.price, "price")
        require_decimal(self.previous_close, "previous_close")
        require_positive(self.price, "price")
        require_positive(self.previous_close, "previous_close")
        if isinstance(self.volume, bool) or not isinstance(self.volume, int) or self.volume < 0:
            raise InvalidValueError("volume must be a non-negative integer.")
        object.__setattr__(self, "as_of", require_utc(self.as_of, "as_of"))
        if not isinstance(self.instrument, Instrument):
            raise InvalidValueError("instrument must be an Instrument.")

    @property
    def change(self) -> Decimal:
        return self.price - self.previous_close

    @property
    def change_percent(self) -> Decimal:
        return self.change / self.previous_close * Decimal(100)
