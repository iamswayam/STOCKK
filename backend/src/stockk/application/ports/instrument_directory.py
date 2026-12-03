from typing import Protocol

from stockk.domain.market.instrument import Instrument


class InstrumentDirectory(Protocol):
    def search(self, query: str, limit: int) -> tuple[Instrument, ...]: ...
