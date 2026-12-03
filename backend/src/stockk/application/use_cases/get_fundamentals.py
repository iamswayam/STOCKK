from dataclasses import dataclass
from datetime import datetime

from stockk.application.ports.fundamentals import FundamentalsProvider
from stockk.domain.evidence.evidence import Evidence
from stockk.domain.evidence.factories import from_fundamentals
from stockk.domain.market.fundamentals import FundamentalsSnapshot
from stockk.domain.market.instrument import Instrument


@dataclass(frozen=True, slots=True)
class FundamentalsResult:
    snapshot: FundamentalsSnapshot
    evidence: Evidence
    from_cache: bool
    retrieved_at: datetime


class GetFundamentals:
    def __init__(self, provider: FundamentalsProvider) -> None:
        self._provider = provider

    async def __call__(self, instrument: Instrument) -> FundamentalsResult:
        sourced = await self._provider.get_fundamentals(instrument)
        evidence = from_fundamentals(sourced.value, sourced.source, sourced.retrieved_at)
        return FundamentalsResult(
            snapshot=sourced.value,
            evidence=evidence,
            from_cache=sourced.from_cache,
            retrieved_at=sourced.retrieved_at,
        )
