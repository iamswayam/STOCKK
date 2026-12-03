from dataclasses import FrozenInstanceError, replace
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from stockk.domain.errors import EvidenceIntegrityError, InvalidValueError
from stockk.domain.evidence.evidence import Evidence, EvidenceKind
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.domain.research.finding import Confidence, Finding
from stockk.domain.research.report import ResearchReport

NOW = datetime(2026, 12, 3, 0, 0, tzinfo=UTC)
STOCK = Instrument("TCS", Exchange.NSE)
OTHER = Instrument("INFY", Exchange.NSE)
SOURCE = SourceRef("market-data")


def evidence(
    *,
    kind: EvidenceKind = EvidenceKind.QUOTE,
    subject: Instrument | None = STOCK,
    data: tuple[tuple[str, str | int | Decimal | bool | None], ...] = (("price", Decimal("10")),),
    summary: str = "TCS last price is 10.",
    retrieved_at: datetime = NOW,
) -> Evidence:
    return Evidence(
        kind=kind,
        subject=subject,
        source=SOURCE,
        as_of=NOW,
        retrieved_at=retrieved_at,
        summary=summary,
        data=data,
    )


def finding(evidence_ids: tuple[str, ...], statement: str = "Price is 10.") -> Finding:
    return Finding(statement, evidence_ids, Confidence.MEDIUM)


def report(
    *,
    findings: tuple[Finding, ...] | object | None = None,
    evidence_items: tuple[Evidence, ...] | object | None = None,
    limitations: tuple[str, ...] | object = (),
) -> ResearchReport:
    first = evidence()
    return ResearchReport(
        subject=STOCK,
        generated_at=NOW,
        summary="A concise research summary.",
        findings=(finding((first.id,)),) if findings is None else findings,  # type: ignore[arg-type]
        evidence=(first,) if evidence_items is None else evidence_items,  # type: ignore[arg-type]
        limitations=limitations,  # type: ignore[arg-type]
    )


@pytest.mark.parametrize(
    ("statement", "ids", "confidence", "message"),
    [
        (" ", ("ev_0123456789abcdef",), Confidence.LOW, "statement"),
        ("A finding", (), Confidence.LOW, "non-empty tuple"),
        ("A finding", ["ev_0123456789abcdef"], Confidence.LOW, "non-empty tuple"),
        (
            "A finding",
            ("ev_0123456789abcdef", "ev_0123456789abcdef"),
            Confidence.HIGH,
            "duplicates",
        ),
        ("A finding", ("not-an-id",), Confidence.HIGH, "ev_"),
        ("A finding", (1,), Confidence.HIGH, "ev_"),
        ("A finding", ("ev_0123456789abcdef",), "high", "confidence"),
    ],
)
def test_finding_rejects_invalid_values(
    statement: str, ids: object, confidence: object, message: str
) -> None:
    with pytest.raises(InvalidValueError, match=message):
        Finding(statement, ids, confidence)  # type: ignore[arg-type]


def test_finding_is_immutable_and_hashable() -> None:
    item = finding(("ev_0123456789abcdef",))
    assert item in {item}
    with pytest.raises(FrozenInstanceError):
        item.statement = "changed"  # type: ignore[misc]


def test_report_citation_helpers_and_value_semantics() -> None:
    cited = evidence()
    unused = evidence(
        data=(("volume", 42),),
        summary="TCS volume is 42.",
    )
    first_finding = finding((cited.id,))
    second_finding = finding((cited.id,), "The same evidence supports this.")
    value = report(
        findings=(first_finding, second_finding),
        evidence_items=(cited, unused),
        limitations=("fundamentals unavailable",),
    )
    assert value.cited_evidence_ids == (cited.id,)
    assert value.unused_evidence == (unused,)
    assert value.evidence_for(first_finding) == (cited,)
    assert value in {value}
    with pytest.raises(FrozenInstanceError):
        value.summary = "changed"  # type: ignore[misc]


def test_report_accepts_news_for_a_different_instrument() -> None:
    news = evidence(
        kind=EvidenceKind.NEWS,
        subject=OTHER,
        data=(("title", "Market update"),),
        summary="Market-wide headline.",
    )
    accepted = report(findings=(finding((news.id,)),), evidence_items=(news,))
    assert accepted.evidence_for(accepted.findings[0]) == (news,)


def test_report_accepts_market_wide_news_for_any_subject() -> None:
    news = evidence(
        kind=EvidenceKind.NEWS,
        subject=None,
        data=(("title", "Market update"),),
        summary="Market-wide headline.",
    )
    accepted = report(findings=(finding((news.id,)),), evidence_items=(news,))
    assert accepted.subject == STOCK
    assert accepted.evidence_for(accepted.findings[0]) == (news,)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"findings": ()}, "at least one finding"),
        ({"findings": []}, "at least one finding"),
        ({"findings": ("wrong",)}, "Finding"),
        ({"evidence_items": []}, "evidence must be a tuple"),
        ({"evidence_items": ("wrong",)}, "Evidence values"),
        ({"limitations": ["missing"]}, "limitations must be a tuple"),
        ({"limitations": ("",)}, "non-empty strings"),
    ],
)
def test_report_rejects_invalid_collections(kwargs: dict[str, object], message: str) -> None:
    with pytest.raises(EvidenceIntegrityError, match=message):
        report(**kwargs)


def test_report_rejects_duplicate_evidence_ids() -> None:
    first = evidence()
    second = replace(first, summary="Different description")
    assert first is not second
    assert first.id == second.id
    with pytest.raises(EvidenceIntegrityError, match="IDs must be unique"):
        report(findings=(finding((first.id,)),), evidence_items=(first, second))


def test_report_rejects_finding_that_cites_missing_evidence() -> None:
    item = evidence()
    with pytest.raises(EvidenceIntegrityError, match="must cite evidence"):
        report(findings=(finding(("ev_0123456789abcdef",)),), evidence_items=(item,))


def test_report_rejects_unrelated_non_news_evidence() -> None:
    unrelated = evidence(subject=OTHER)
    with pytest.raises(EvidenceIntegrityError, match="must match its subject"):
        report(findings=(finding((unrelated.id,)),), evidence_items=(unrelated,))


def test_report_rejects_invalid_subject_type() -> None:
    item = evidence()
    with pytest.raises(EvidenceIntegrityError, match="subject must be an Instrument"):
        ResearchReport(
            subject="TCS",  # type: ignore[arg-type]
            generated_at=NOW,
            summary="Summary",
            findings=(finding((item.id,)),),
            evidence=(item,),
        )


def test_report_requires_utc_generation_time() -> None:
    item = evidence()
    with pytest.raises(InvalidValueError, match="timezone-aware"):
        ResearchReport(
            subject=STOCK,
            generated_at=NOW.replace(tzinfo=None),
            summary="Summary",
            findings=(finding((item.id,)),),
            evidence=(item,),
        )


def test_report_requires_nonempty_summary() -> None:
    item = evidence()
    with pytest.raises(InvalidValueError, match="summary"):
        ResearchReport(
            subject=STOCK,
            generated_at=NOW,
            summary=" ",
            findings=(finding((item.id,)),),
            evidence=(item,),
        )
