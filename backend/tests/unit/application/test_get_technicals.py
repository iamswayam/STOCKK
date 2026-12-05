from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest

from stockk.application.ports.market_data import Sourced
from stockk.application.use_cases.get_technicals import GetTechnicals
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.domain.market.price_bar import PriceBar
from stockk.domain.market.quote import Quote

NOW = datetime(2026, 12, 5, 0, 0, tzinfo=UTC)
INSTRUMENT = Instrument("RELIANCE", Exchange.NSE)
SOURCE = SourceRef("synthetic", "https://example.test/market-data")


class FakeMarketDataProvider:
    name = "synthetic"

    async def get_quote(self, instrument: Instrument) -> Sourced[Quote]:
        raise NotImplementedError

    async def get_price_history(
        self, instrument: Instrument, start: date, end: date
    ) -> Sourced[tuple[PriceBar, ...]]:
        bars = tuple(
            PriceBar(
                instrument,
                date(2026, 1, 1) + timedelta(days=index),
                Decimal(98 + index),
                Decimal(102 + index),
                Decimal(97 + index),
                Decimal(100 + index),
                1000,
            )
            for index in range(220)
        )
        return Sourced(bars, SOURCE, NOW, True)


@pytest.mark.anyio
async def test_get_technicals_preserves_cache_source_and_evidence_ids() -> None:
    result = await GetTechnicals(FakeMarketDataProvider())(INSTRUMENT)

    assert result.bars_used == 220
    assert result.as_of == date(2026, 8, 8)
    assert result.from_cache is True
    assert result.source_provider == "synthetic"
    assert result.trend.sma20.evidence_id is not None
    assert result.trend.sma20.evidence_id.startswith("ev_")
    assert result.momentum.rsi14.evidence_id is not None
    assert result.momentum.rsi14.evidence_id.startswith("ev_")
    assert result.volatility.atr14.evidence_id is not None
    assert result.volatility.atr14.evidence_id.startswith("ev_")
    assert result.range.high.evidence_id is not None
    assert result.range.high.evidence_id.startswith("ev_")
