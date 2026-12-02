from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from stockk.domain.errors import EvidenceIntegrityError
from stockk.domain.evidence.evidence import Evidence, EvidenceKind
from stockk.domain.market.instrument import Instrument
from stockk.domain.research.finding import Finding
from stockk.domain.validation import require_non_empty, require_utc


@dataclass(frozen=True, slots=True)
class ResearchReport:
    subject: Instrument
    generated_at: datetime
    summary: str
    findings: tuple[Finding, ...]
    evidence: tuple[Evidence, ...]
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "generated_at", require_utc(self.generated_at, "generated_at"))
        require_non_empty(self.summary, "summary")
        if not isinstance(self.subject, Instrument):
            raise EvidenceIntegrityError("report subject must be an Instrument.")
        if not isinstance(self.findings, tuple) or not self.findings:
            raise EvidenceIntegrityError("a report must contain at least one finding.")
        if not isinstance(self.evidence, tuple):
            raise EvidenceIntegrityError("report evidence must be a tuple.")
        if not isinstance(self.limitations, tuple):
            raise EvidenceIntegrityError("report limitations must be a tuple.")
        if any(not isinstance(item, Finding) for item in self.findings):
            raise EvidenceIntegrityError("report findings must contain Finding values.")
        if any(not isinstance(item, Evidence) for item in self.evidence):
            raise EvidenceIntegrityError("report evidence must contain Evidence values.")
        if any(not isinstance(item, str) or not item.strip() for item in self.limitations):
            raise EvidenceIntegrityError("report limitations must be non-empty strings.")

        evidence_by_id: dict[str, Evidence] = {}
        for item in self.evidence:
            if item.id in evidence_by_id:
                raise EvidenceIntegrityError("report evidence IDs must be unique.")
            if item.subject != self.subject and item.kind is not EvidenceKind.NEWS:
                raise EvidenceIntegrityError(
                    "report evidence must match its subject unless it is news."
                )
            evidence_by_id[item.id] = item
        for finding in self.findings:
            if any(evidence_id not in evidence_by_id for evidence_id in finding.evidence_ids):
                raise EvidenceIntegrityError("each finding must cite evidence in the report.")

    @property
    def cited_evidence_ids(self) -> tuple[str, ...]:
        cited: dict[str, None] = {}
        for finding in self.findings:
            for evidence_id in finding.evidence_ids:
                cited.setdefault(evidence_id, None)
        return tuple(cited)

    @property
    def unused_evidence(self) -> tuple[Evidence, ...]:
        cited = set(self.cited_evidence_ids)
        return tuple(item for item in self.evidence if item.id not in cited)

    def evidence_for(self, finding: Finding) -> tuple[Evidence, ...]:
        evidence_by_id = {item.id: item for item in self.evidence}
        return tuple(evidence_by_id[item] for item in finding.evidence_ids)
