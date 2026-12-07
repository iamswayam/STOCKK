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


class LlmRateLimitedError(ExternalServiceUnavailableError):
    code: ClassVar[str] = "llm_rate_limited"
    message: ClassVar[str] = "A language model provider is temporarily rate-limiting requests."

    def __init__(self, retry_after_seconds: float | None = None) -> None:
        self.retry_after_seconds = retry_after_seconds
        super().__init__()


class LlmUnavailableError(ExternalServiceUnavailableError):
    code: ClassVar[str] = "llm_unavailable"
    message: ClassVar[str] = "No language model provider is currently available."

    def __init__(self, missing_keys: tuple[str, ...] = ()) -> None:
        self.missing_keys = missing_keys
        super().__init__()


class LlmTemporaryUnavailableError(LlmUnavailableError):
    code: ClassVar[str] = "llm_temporarily_unavailable"


class AgentDisabledError(ExternalServiceUnavailableError):
    code: ClassVar[str] = "agent_disabled"
    message: ClassVar[str] = "The research agent is disabled."


class AgentTimeoutError(ExternalServiceUnavailableError):
    code: ClassVar[str] = "agent_timeout"
    message: ClassVar[str] = "The research agent exceeded its time budget."


class LlmInputTooLargeError(ExternalServiceUnavailableError):
    code: ClassVar[str] = "llm_input_too_large"
    message: ClassVar[str] = (
        "The estimated model input exceeds the configured 6,000-token safety limit."
    )


class AgentBusyError(Exception):
    message: ClassVar[str] = "Agent is busy."
