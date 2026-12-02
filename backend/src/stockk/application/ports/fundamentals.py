from typing import Protocol

from stockk.application.ports.market_data import Sourced
from stockk.domain.market.fundamentals import FundamentalsSnapshot
from stockk.domain.market.instrument import Instrument


class FundamentalsProvider(Protocol):
    name: str

    async def get_fundamentals(self, instrument: Instrument) -> Sourced[FundamentalsSnapshot]: ...
