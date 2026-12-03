from datetime import UTC, datetime
from decimal import Decimal

import pytest

from stockk.application.errors import NotFoundError
from stockk.application.ports.market_data import Sourced
from stockk.application.use_cases.get_fundamentals import GetFundamentals
from stockk.application.use_cases.get_news import GetNews
from stockk.domain.errors import InvalidValueError
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.fundamentals import FundamentalsSnapshot
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.domain.news.news_item import NewsItem

NOW = datetime(2026, 12, 3, 10, 0, tzinfo=UTC)
INSTRUMENT = Instrument("TCS", Exchange.NSE)
SOURCE = SourceRef("synthetic", "https://example.com/feed")


class FakeProvider:
    name = "synthetic"

    def __init__(self) -> None:
        self.fail: Exception | None = None

    async def get_fundamentals(self, instrument: Instrument) -> Sourced[FundamentalsSnapshot]:
        if self.fail is not None:
            raise self.fail
        snapshot = FundamentalsSnapshot(
            instrument,
            NOW,
            None,
            Decimal("10"),
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
        )
        return Sourced(snapshot, SOURCE, NOW, True)

    async def get_news(
        self, instrument: Instrument | None, limit: int
    ) -> Sourced[tuple[NewsItem, ...]]:
        if self.fail is not None:
            raise self.fail
        items = (
            NewsItem(
                "Fictional market headline",
                "https://example.com/market",
                "Example Publisher",
                NOW,
            ),
        )
        return Sourced(items[:limit], SOURCE, NOW, True)


@pytest.mark.anyio
async def test_fundamentals_use_case_preserves_cache_and_source_evidence() -> None:
    result = await GetFundamentals(FakeProvider())(INSTRUMENT)

    assert result.snapshot.instrument == INSTRUMENT
    assert result.evidence.kind.value == "FUNDAMENTALS"
    assert result.evidence.source == SOURCE
    assert result.evidence.retrieved_at == NOW
    assert result.from_cache is True
    assert result.retrieved_at == NOW


@pytest.mark.anyio
async def test_news_use_case_builds_market_wide_evidence_and_checks_limit() -> None:
    provider = FakeProvider()
    result = await GetNews(provider)(None, 1)

    assert result.items[0].instrument is None
    assert result.evidences[0].subject is None
    assert result.evidences[0].kind.value == "NEWS"
    assert result.from_cache is True
    for invalid_limit in (0, 51, True, 1.5):
        with pytest.raises(InvalidValueError, match="between 1 and 50"):
            await GetNews(provider)(None, invalid_limit)  # type: ignore[arg-type]


@pytest.mark.anyio
async def test_use_cases_preserve_application_errors() -> None:
    provider = FakeProvider()
    provider.fail = NotFoundError()

    with pytest.raises(NotFoundError):
        await GetFundamentals(provider)(INSTRUMENT)
    with pytest.raises(NotFoundError):
        await GetNews(provider)(INSTRUMENT, 10)
