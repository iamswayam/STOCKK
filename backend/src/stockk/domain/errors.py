from typing import ClassVar


class DomainError(Exception):
    code: ClassVar[str] = "domain_error"
    message: ClassVar[str] = "The request violates a domain rule."

    def __init__(self) -> None:
        super().__init__(self.message)
