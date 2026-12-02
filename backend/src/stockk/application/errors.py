from typing import ClassVar


class ApplicationError(Exception):
    code: ClassVar[str] = "application_error"
    message: ClassVar[str] = "The operation could not be completed."

    def __init__(self) -> None:
        super().__init__(self.message)


class NotFoundError(ApplicationError):
    code: ClassVar[str] = "not_found"
    message: ClassVar[str] = "The requested resource was not found."


class ExternalServiceUnavailableError(ApplicationError):
    code: ClassVar[str] = "external_service_unavailable"
    message: ClassVar[str] = "An external service is temporarily unavailable."


class ProviderRateLimitedError(ExternalServiceUnavailableError):
    code: ClassVar[str] = "provider_rate_limited"
    message: ClassVar[str] = "The market data provider is temporarily rate-limiting requests."
