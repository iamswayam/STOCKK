from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from stockk.domain.errors import InvalidValueError
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.instrument import Instrument
from stockk.domain.validation import require_non_empty, require_utc


class EvidenceKind(StrEnum):
    QUOTE = "QUOTE"
    PRICE_HISTORY = "PRICE_HISTORY"
    FUNDAMENTALS = "FUNDAMENTALS"
    NEWS = "NEWS"
    INDICATOR = "INDICATOR"


type EvidenceValue = str | int | Decimal | bool | None


def _value_as_string(value: EvidenceValue) -> str:
    if isinstance(value, Decimal):
        return str(value)
    if value is None:
        return "None"
    if isinstance(value, bool):
        return "True" if value else "False"
    return str(value)


@dataclass(frozen=True, slots=True)
class Evidence:
    kind: EvidenceKind
    subject: Instrument | None
    source: SourceRef
    as_of: datetime
    retrieved_at: datetime
    summary: str
    data: tuple[tuple[str, EvidenceValue], ...]

    def __post_init__(self) -> None:
        if not isinstance(self.kind, EvidenceKind):
            raise InvalidValueError("kind must be an EvidenceKind.")
        if self.subject is None and self.kind is not EvidenceKind.NEWS:
            raise InvalidValueError("subject may be None only for NEWS evidence.")
        if self.subject is not None and not isinstance(self.subject, Instrument):
            raise InvalidValueError("subject must be an Instrument.")
        if not isinstance(self.source, SourceRef):
            raise InvalidValueError("source must be a SourceRef.")
        object.__setattr__(self, "as_of", require_utc(self.as_of, "as_of"))
        object.__setattr__(self, "retrieved_at", require_utc(self.retrieved_at, "retrieved_at"))
        summary = require_non_empty(self.summary, "summary")
        if len(summary.splitlines()) != 1:
            raise InvalidValueError("summary must be a single line.")
        if not isinstance(self.data, tuple):
            raise InvalidValueError("data must be a tuple of key-value pairs.")

        seen: set[str] = set()
        normalized: list[tuple[str, EvidenceValue]] = []
        for entry in self.data:
            if not isinstance(entry, tuple) or len(entry) != 2:
                raise InvalidValueError("each data entry must be a key-value pair.")
            key, value = entry
            if not isinstance(key, str) or not key:
                raise InvalidValueError("evidence data keys must be non-empty strings.")
            if key in seen:
                raise InvalidValueError(f"duplicate evidence data key: {key}.")
            if not (value is None or isinstance(value, (str, int, Decimal, bool))):
                raise InvalidValueError(f"unsupported evidence value for key: {key}.")
            if isinstance(value, Decimal) and not value.is_finite():
                raise InvalidValueError(f"evidence value for {key} must be finite.")
            seen.add(key)
            normalized.append((key, value))
        object.__setattr__(self, "summary", summary)
        object.__setattr__(self, "data", tuple(sorted(normalized, key=lambda item: item[0])))

    def as_dict(self) -> dict[str, EvidenceValue]:
        return dict(self.data)

    @property
    def id(self) -> str:
        data_string = "|".join(f"{key}={_value_as_string(value)}" for key, value in self.data)
        subject_key = self.subject.key if self.subject is not None else "MARKET"
        canonical = (
            f"{self.kind.value}|{self.source.provider}|{subject_key}|"
            f"{self.as_of.isoformat()}|{data_string}"
        )
        return f"ev_{hashlib.sha256(canonical.encode('utf-8')).hexdigest()[:16]}"
