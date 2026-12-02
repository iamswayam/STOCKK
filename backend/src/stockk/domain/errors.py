from typing import ClassVar


class DomainError(Exception):
    code: ClassVar[str] = "domain_error"
    default_message: ClassVar[str] = "The request violates a domain rule."
    message: str

    def __init__(self, message: str | None = None) -> None:
        self.message = message or type(self).default_message
        super().__init__(self.message)


class InvalidValueError(DomainError):
    code: ClassVar[str] = "invalid_value"
    default_message: ClassVar[str] = "A domain value is invalid."


class EvidenceIntegrityError(DomainError):
    code: ClassVar[str] = "evidence_integrity_error"
    default_message: ClassVar[str] = "The research report has invalid evidence references."
