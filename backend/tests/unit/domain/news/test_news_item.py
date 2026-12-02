from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta, timezone

import pytest

from stockk.domain.errors import InvalidValueError
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.domain.news.news_item import NewsItem

PUBLISHED = datetime(2026, 12, 3, 0, 0, tzinfo=UTC)
STOCK = Instrument("TCS", Exchange.NSE)


def news_item(**changes: object) -> NewsItem:
    values: dict[str, object] = {
        "title": "Quarterly results announced",
        "url": "https://example.test/headline",
        "publisher": "Example News",
        "published_at": PUBLISHED,
        "instrument": STOCK,
    }
    values.update(changes)
    return NewsItem(**values)  # type: ignore[arg-type]


def test_news_item_with_optional_instrument_and_immutability() -> None:
    item = news_item()
    assert item.instrument == STOCK
    assert item in {item}
    with pytest.raises(FrozenInstanceError):
        item.title = "changed"  # type: ignore[misc]
    assert news_item(instrument=None).instrument is None


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("title", "", "title"),
        ("title", "   ", "title"),
        ("url", "ftp://example.test", "http://"),
        ("url", " https://example.test", "http://"),
        ("url", " ", "url"),
        ("publisher", "", "publisher"),
        ("published_at", PUBLISHED.replace(tzinfo=None), "timezone-aware"),
        (
            "published_at",
            PUBLISHED.replace(tzinfo=timezone(timedelta(hours=5, minutes=30))),
            "UTC offset",
        ),
        ("instrument", "TCS", "Instrument"),
    ],
)
def test_news_item_rejects_invalid_fields(field: str, value: object, message: str) -> None:
    with pytest.raises(InvalidValueError, match=message):
        news_item(**{field: value})
