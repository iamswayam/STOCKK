from __future__ import annotations

from datetime import datetime

from stockk.domain.errors import InvalidValueError
from stockk.domain.evidence.evidence import Evidence, EvidenceKind, EvidenceValue
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.fundamentals import FundamentalsSnapshot
from stockk.domain.market.instrument import Instrument
from stockk.domain.market.quote import Quote
from stockk.domain.news.news_item import NewsItem
from stockk.domain.validation import require_non_empty, require_utc


def from_quote(quote: Quote, source: SourceRef, retrieved_at: datetime) -> Evidence:
    data: tuple[tuple[str, EvidenceValue], ...] = (
        ("change", quote.change),
        ("change_percent", quote.change_percent),
        ("previous_close", quote.previous_close),
        ("price", quote.price),
        ("volume", quote.volume),
    )
    return Evidence(
        kind=EvidenceKind.QUOTE,
        subject=quote.instrument,
        source=source,
        as_of=quote.as_of,
        retrieved_at=retrieved_at,
        summary=(
            f"{quote.instrument.symbol} last price {quote.price}; "
            f"change {quote.change} ({quote.change_percent}%)."
        ),
        data=data,
    )


def from_fundamentals(
    snapshot: FundamentalsSnapshot, source: SourceRef, retrieved_at: datetime
) -> Evidence:
    values = {
        field: getattr(snapshot, field)
        for field in (
            "market_cap",
            "pe_ratio",
            "pb_ratio",
            "eps",
            "dividend_yield",
            "roe",
            "debt_to_equity",
            "revenue",
            "net_income",
        )
        if getattr(snapshot, field) is not None
    }
    data: tuple[tuple[str, EvidenceValue], ...] = tuple(values.items())
    return Evidence(
        kind=EvidenceKind.FUNDAMENTALS,
        subject=snapshot.instrument,
        source=source,
        as_of=snapshot.as_of,
        retrieved_at=retrieved_at,
        summary=(
            f"{snapshot.instrument.symbol} fundamentals snapshot with "
            f"{len(data)} reported metric(s)."
        ),
        data=data,
    )


def from_news_item(
    item: NewsItem,
    source: SourceRef,
    retrieved_at: datetime,
    subject: Instrument | None = None,
) -> Evidence:
    evidence_subject = item.instrument or subject
    if evidence_subject is None:
        raise InvalidValueError("A subject instrument is required to create news evidence.")
    data: tuple[tuple[str, EvidenceValue], ...] = (
        ("published_at", item.published_at.isoformat()),
        ("publisher", item.publisher),
        ("title", item.title),
        ("url", item.url),
    )
    return Evidence(
        kind=EvidenceKind.NEWS,
        subject=evidence_subject,
        source=source,
        as_of=item.published_at,
        retrieved_at=retrieved_at,
        summary=f"News headline for {evidence_subject.symbol}: {item.title}",
        data=data,
    )


def from_indicator(
    name: str,
    value: EvidenceValue,
    instrument: Instrument,
    source: SourceRef,
    as_of: datetime,
    retrieved_at: datetime,
    inputs_description: str,
) -> Evidence:
    indicator_name = require_non_empty(name, "name")
    description = require_non_empty(inputs_description, "inputs_description")
    require_utc(as_of, "as_of")
    metric_value: EvidenceValue = value
    return Evidence(
        kind=EvidenceKind.INDICATOR,
        subject=instrument,
        source=source,
        as_of=as_of,
        retrieved_at=retrieved_at,
        summary=f"{indicator_name} for {instrument.symbol}: {_format_value(metric_value)}.",
        data=(("inputs", description), ("name", indicator_name), ("value", metric_value)),
    )


def _format_value(value: EvidenceValue) -> str:
    if value is None:
        return "None"
    return str(value)
