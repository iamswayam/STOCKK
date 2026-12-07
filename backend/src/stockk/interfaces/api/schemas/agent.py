from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from stockk.domain.market.instrument import Exchange


class AgentAskRequest(BaseModel):
    exchange: Exchange
    symbol: str = Field(min_length=1, max_length=32)
    question: str = Field(min_length=3, max_length=300)

    @field_validator("question")
    @classmethod
    def normalize_question(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if not 3 <= len(normalized) <= 300:
            raise ValueError("question must contain between 3 and 300 characters.")
        return normalized


class AgentFindingResponse(BaseModel):
    statement: str
    confidence: str
    evidence_ids: tuple[str, ...]


class AgentEvidenceResponse(BaseModel):
    id: str
    kind: str
    summary: str
    source_provider: str
    as_of: datetime
    retrieved_at: datetime


class AgentAskResponse(BaseModel):
    summary: str
    findings: tuple[AgentFindingResponse, ...]
    evidence: tuple[AgentEvidenceResponse, ...]
    tools_used: tuple[str, ...]
    model_calls: int
    providers_used: tuple[str, ...]
    limitations: tuple[str, ...]
    degraded: bool
    from_cache: bool
    disclaimer: str


class ProviderUsageResponse(BaseModel):
    requests: int
    input_tokens: int
    output_tokens: int
    limit: int
    remaining: int


class AgentUsageResponse(BaseModel):
    providers: dict[str, ProviderUsageResponse]
