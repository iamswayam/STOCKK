from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum

from stockk.domain.errors import InvalidValueError
from stockk.domain.validation import require_non_empty

_EVIDENCE_ID_PATTERN = re.compile(r"ev_[0-9a-f]{16}")


class Confidence(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


@dataclass(frozen=True, slots=True)
class Finding:
    statement: str
    evidence_ids: tuple[str, ...]
    confidence: Confidence

    def __post_init__(self) -> None:
        require_non_empty(self.statement, "statement")
        if not isinstance(self.evidence_ids, tuple) or not self.evidence_ids:
            raise InvalidValueError("evidence_ids must be a non-empty tuple.")
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise InvalidValueError("evidence_ids must not contain duplicates.")
        if any(
            not isinstance(evidence_id, str) or _EVIDENCE_ID_PATTERN.fullmatch(evidence_id) is None
            for evidence_id in self.evidence_ids
        ):
            raise InvalidValueError(
                "each evidence_id must match ev_ followed by 16 lowercase hex digits."
            )
        if not isinstance(self.confidence, Confidence):
            raise InvalidValueError("confidence must be LOW, MEDIUM, or HIGH.")
