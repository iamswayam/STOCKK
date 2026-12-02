from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum

from stockk.domain.errors import InvalidValueError
from stockk.domain.validation import require_non_empty

_ISIN_PATTERN = re.compile(r"IN[A-Z0-9]{10}")


class Exchange(StrEnum):
    NSE = "NSE"
    BSE = "BSE"


@dataclass(frozen=True, slots=True)
class Instrument:
    symbol: str
    exchange: Exchange
    name: str | None = None
    isin: str | None = None
    sector: str | None = None

    def __post_init__(self) -> None:
        symbol = require_non_empty(self.symbol, "symbol").upper()
        if any(character.isspace() for character in symbol):
            raise InvalidValueError("symbol must not contain whitespace.")
        if not isinstance(self.exchange, Exchange):
            raise InvalidValueError("exchange must be NSE or BSE.")
        if self.isin is not None and (
            not isinstance(self.isin, str) or _ISIN_PATTERN.fullmatch(self.isin) is None
        ):
            raise InvalidValueError("isin must match the Indian ISIN format.")
        object.__setattr__(self, "symbol", symbol)

    @property
    def key(self) -> str:
        return f"{self.exchange.value}:{self.symbol}"
