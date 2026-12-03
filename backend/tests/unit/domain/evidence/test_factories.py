from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest

from stockk.domain.errors import InvalidValueError
from stockk.domain.evidence.evidence import EvidenceKind
from stockk.domain.evidence.factories import (
    from_fundamentals,
    from_indicator,
    from_news_item,
    from_quote,
)
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.fundamentals import FundamentalsSnapshot
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.domain.market.quote import Quote
from stockk.domain.news.news_item import NewsItem

D = Decimal
AS_OF = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)
RETRIEVED = AS_OF + timedelta(minutes=2)
STOCK = Instrument("TCS", Exchange.NSE)
SOURCE = SourceRef("market-data")


def test_from_quote_builds_quote_evidence() -> None:
    quote = Quote(STOCK, D("105"), D("100"), 50, AS_OF)
    result = from_quote(quote, SOURCE, RETRIEVED)
    assert result.kind is EvidenceKind.QUOTE
    assert result.subject == STOCK
    assert result.data == (
        ("change", D("5")),
        ("change_percent", D("5")),
        ("previous_close", D("100")),
        ("price", D("105")),
        ("volume", 50),
    )
    assert "TCS" in result.summary


def test_from_fundamentals_omits_missing_metrics() -> None:
    snapshot = FundamentalsSnapshot(
        instrument=STOCK,
        as_of=AS_OF,
        period_end=date(2026, 9, 30),
        market_cap=D("1000"),
        pe_ratio=None,
        pb_ratio=D("3.2"),
        eps=None,
        dividend_yield=None,
        roe=None,
        debt_to_equity=None,
        revenue=None,
        net_income=None,
    )
    result = from_fundamentals(snapshot, SOURCE, RETRIEVED)
    assert result.kind is EvidenceKind.FUNDAMENTALS
    assert result.as_dict() == {"market_cap": D("1000"), "pb_ratio": D("3.2")}


def test_from_news_item_builds_headline_only_evidence() -> None:
    item = NewsItem(
        "Results released",
        "https://example.test/results",
        "Publisher",
        AS_OF,
        STOCK,
    )
    result = from_news_item(item, SOURCE, RETRIEVED)
    assert result.kind is EvidenceKind.NEWS
    assert result.as_dict() == {
        "published_at": AS_OF.isoformat(),
        "publisher": "Publisher",
        "title": "Results released",
        "url": "https://example.test/results",
    }
    assert "Results released" in result.summary


def test_from_news_item_uses_optional_instrument_as_evidence_subject() -> None:
    item = NewsItem("Market update", "https://example.test", "Publisher", AS_OF)
    market_news = from_news_item(item, SOURCE, RETRIEVED)
    assert market_news.subject is None
    assert market_news.kind is EvidenceKind.NEWS
    assert "Market-wide" in market_news.summary

    instrument_news = from_news_item(
        NewsItem("Results released", "https://example.test/results", "Publisher", AS_OF, STOCK),
        SOURCE,
        RETRIEVED,
    )
    assert instrument_news.subject == STOCK


def test_from_indicator_records_inputs_and_value() -> None:
    result = from_indicator(
        "RSI",
        D("62.5"),
        STOCK,
        SOURCE,
        AS_OF,
        RETRIEVED,
        "14 daily close prices",
    )
    assert result.kind is EvidenceKind.INDICATOR
    assert result.as_dict() == {
        "inputs": "14 daily close prices",
        "name": "RSI",
        "value": D("62.5"),
    }
    assert (
        from_indicator("coverage", None, STOCK, SOURCE, AS_OF, RETRIEVED, "source check").as_dict()[
            "value"
        ]
        is None
    )


@pytest.mark.parametrize(
    ("name", "description", "message"),
    [("", "inputs", "name"), ("RSI", "  ", "inputs_description")],
)
def test_from_indicator_rejects_empty_descriptions(
    name: str, description: str, message: str
) -> None:
    with pytest.raises(InvalidValueError, match=message):
        from_indicator(name, 1, STOCK, SOURCE, AS_OF, RETRIEVED, description)
