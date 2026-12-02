from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from stockk.domain.errors import InvalidValueError
from stockk.domain.evidence.evidence import Evidence, EvidenceKind
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.instrument import Exchange, Instrument

D = Decimal
AS_OF = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
STOCK = Instrument("TCS", Exchange.NSE)
SOURCE = SourceRef("test-feed")


def evidence(**changes: object) -> Evidence:
    values: dict[str, object] = {
        "kind": EvidenceKind.QUOTE,
        "subject": STOCK,
        "source": SOURCE,
        "as_of": AS_OF,
        "retrieved_at": AS_OF - timedelta(days=1),
        "summary": "TCS last price is 42.",
        "data": (("z", D("2.50")), ("a", "x"), ("flag", True), ("missing", None)),
    }
    values.update(changes)
    return Evidence(**values)  # type: ignore[arg-type]


@pytest.mark.parametrize("provider", ["", "UPPER", "has space", "two--hyphens", "_bad"])
def test_source_ref_rejects_non_slug_provider(provider: str) -> None:
    with pytest.raises(InvalidValueError, match="lowercase slug"):
        SourceRef(provider)


@pytest.mark.parametrize("url", ["ftp://host", " https://host", ""])
def test_source_ref_rejects_non_http_url(url: str) -> None:
    with pytest.raises(InvalidValueError, match="source url"):
        SourceRef("provider", url)


def test_source_ref_valid_value_semantics() -> None:
    source = SourceRef("provider-2", "https://example.test/source")
    assert source in {source}


def test_evidence_sorts_data_provides_mapping_and_is_hashable() -> None:
    item = evidence()
    assert tuple(key for key, _ in item.data) == ("a", "flag", "missing", "z")
    assert item.as_dict() == {
        "a": "x",
        "flag": True,
        "missing": None,
        "z": D("2.50"),
    }
    assert item in {item}
    with pytest.raises(FrozenInstanceError):
        item.summary = "changed"  # type: ignore[misc]


def test_evidence_id_is_stable_for_same_content_and_order_independent() -> None:
    original = evidence()
    reordered = evidence(data=tuple(reversed(original.data)))
    assert original.id == reordered.id
    assert original.id == "ev_2aba900870c88055"


def test_market_wide_news_evidence_id_uses_market_token() -> None:
    item = evidence(
        kind=EvidenceKind.NEWS,
        subject=None,
        source=SourceRef("test-feed"),
        data=(("title", "Market outlook"),),
        summary="Market-wide news headline.",
    )
    assert item.id == "ev_ea9f24071f548649"


@pytest.mark.parametrize(
    "changes",
    [
        {"kind": EvidenceKind.NEWS},
        {"source": SourceRef("other")},
        {"subject": Instrument("INFY", Exchange.NSE)},
        {"as_of": AS_OF + timedelta(seconds=1)},
        {"data": (("z", D("2.51")), ("a", "x"), ("flag", True), ("missing", None))},
    ],
)
def test_evidence_id_changes_with_canonical_content(changes: dict[str, object]) -> None:
    assert evidence().id != evidence(**changes).id


def test_evidence_id_ignores_noncanonical_metadata() -> None:
    original = evidence()
    changed_metadata = evidence(
        retrieved_at=AS_OF + timedelta(days=3),
        summary="A different safe summary.",
        source=SourceRef("test-feed", "https://example.test"),
    )
    assert original.id == changed_metadata.id


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"kind": "QUOTE"}, "EvidenceKind"),
        ({"subject": "TCS"}, "Instrument"),
        ({"source": "feed"}, "SourceRef"),
        ({"as_of": AS_OF.replace(tzinfo=None)}, "timezone-aware"),
        (
            {"retrieved_at": AS_OF.replace(tzinfo=timezone(timedelta(hours=-4)))},
            "UTC offset",
        ),
        ({"summary": ""}, "summary"),
        ({"summary": "line one\nline two"}, "single line"),
        ({"data": []}, "tuple"),
        ({"data": (("same", "a"), ("same", "b"))}, "duplicate"),
        ({"data": (("", "empty key"),)}, "non-empty"),
        ({"data": (("bad", object()),)}, "unsupported"),
        ({"data": (("bad", D("NaN")),)}, "finite"),
        ({"data": (("not-pair",),)}, "key-value pair"),
    ],
)
def test_evidence_rejects_invalid_values(changes: dict[str, object], message: str) -> None:
    with pytest.raises(InvalidValueError, match=message):
        evidence(**changes)


def test_evidence_rejects_missing_subject_unless_news() -> None:
    with pytest.raises(InvalidValueError, match="only for NEWS"):
        evidence(subject=None)


def test_news_evidence_accepts_missing_subject() -> None:
    item = evidence(kind=EvidenceKind.NEWS, subject=None)
    assert item.subject is None
