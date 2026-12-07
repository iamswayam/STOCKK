from typing import Annotated

from fastapi import APIRouter, Depends, Request

from stockk.agents.research_agent import AgentResult, ResearchAgent
from stockk.domain.market.instrument import Instrument
from stockk.interfaces.api.schemas.agent import (
    AgentAskRequest,
    AgentAskResponse,
    AgentEvidenceResponse,
    AgentFindingResponse,
    AgentUsageResponse,
    ProviderUsageResponse,
)

router = APIRouter(prefix="/api/v1/agent", tags=["agent"])


def get_research_agent(request: Request) -> ResearchAgent:
    agent = getattr(request.app.state, "research_agent", None)
    if not isinstance(agent, ResearchAgent):
        raise RuntimeError("Research agent was not configured.")
    return agent


@router.post("/ask", response_model=AgentAskResponse)
async def ask_agent(
    payload: AgentAskRequest,
    agent: Annotated[ResearchAgent, Depends(get_research_agent)],
) -> AgentAskResponse:
    instrument = Instrument(symbol=payload.symbol, exchange=payload.exchange)
    result = await agent.ask(instrument, payload.question)
    return _response(result)


@router.get("/usage", response_model=AgentUsageResponse)
async def get_agent_usage(
    agent: Annotated[ResearchAgent, Depends(get_research_agent)],
) -> AgentUsageResponse:
    usage = await agent.usage_summary()
    return AgentUsageResponse(
        providers={name: ProviderUsageResponse(**values) for name, values in usage.items()}
    )


def _response(result: AgentResult) -> AgentAskResponse:
    return AgentAskResponse(
        summary=result.summary,
        findings=tuple(
            AgentFindingResponse(
                statement=finding.statement,
                confidence=finding.confidence.value.lower(),
                evidence_ids=finding.evidence_ids,
            )
            for finding in result.findings
        ),
        evidence=tuple(
            AgentEvidenceResponse(
                id=item.id,
                kind=item.kind.value,
                summary=item.summary,
                source_provider=item.source.provider,
                as_of=item.as_of,
                retrieved_at=item.retrieved_at,
            )
            for item in result.evidence
        ),
        tools_used=result.tools_used,
        model_calls=result.model_calls,
        providers_used=result.providers_used,
        limitations=result.limitations,
        degraded=result.degraded,
        from_cache=result.from_cache,
        disclaimer=result.disclaimer,
    )
