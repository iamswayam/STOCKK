from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import NotRequired, TypedDict, cast

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from stockk.agents.prompts import SYSTEM_PROMPT
from stockk.agents.tools import EvidenceBook, ResearchTools, ToolResult
from stockk.application.errors import (
    AgentBusyError,
    AgentDisabledError,
    AgentTimeoutError,
    LlmUnavailableError,
)
from stockk.application.ports.fundamentals import FundamentalsProvider
from stockk.application.ports.language_model import ModelMessage
from stockk.application.ports.market_data import MarketDataProvider
from stockk.application.ports.news import NewsProvider
from stockk.core.config import Settings
from stockk.domain.errors import EvidenceIntegrityError
from stockk.domain.evidence.evidence import Evidence
from stockk.domain.market.instrument import Instrument
from stockk.domain.research.finding import Confidence, Finding
from stockk.domain.research.report import ResearchReport
from stockk.infrastructure.llm.chain import LanguageModelChain
from stockk.infrastructure.llm.usage import LlmUsageStore

_DISCLAIMER = "Research aid, not investment advice."
_DEGRADED_SUMMARY = "Could not produce a fully cited answer"
_JSON_PATTERN = re.compile(r"```(?:json)?\s*(.*?)```", re.IGNORECASE | re.DOTALL)
_CONFIDENCE_MAP = {
    "low": Confidence.LOW,
    "medium": Confidence.MEDIUM,
    "high": Confidence.HIGH,
}


@dataclass(frozen=True, slots=True)
class AgentResult:
    summary: str
    findings: tuple[Finding, ...]
    evidence: tuple[Evidence, ...]
    tools_used: tuple[str, ...]
    model_calls: int
    providers_used: tuple[str, ...]
    limitations: tuple[str, ...]
    degraded: bool
    from_cache: bool = False
    disclaimer: str = _DISCLAIMER


class AgentState(TypedDict, total=False):
    question: str
    instrument: Instrument
    tools: ResearchTools
    evidence_book: EvidenceBook
    messages: list[ModelMessage]
    tool_memory: dict[str, ToolResult]
    tool_names: tuple[str, ...]
    tools_used: list[str]
    candidate: dict[str, object]
    error: str
    response_text: str
    providers_used: list[str]
    model_calls: int
    repair_attempted: bool
    report: ResearchReport
    result: AgentResult
    next_step: str
    budget_error: NotRequired[str]


class ResearchAgent:
    def __init__(
        self,
        settings: Settings,
        chain: LanguageModelChain,
        usage: LlmUsageStore,
        market_data: MarketDataProvider,
        fundamentals: FundamentalsProvider,
        news: NewsProvider,
    ) -> None:
        self._settings = settings
        self._chain = chain
        self._usage = usage
        self._market_data = market_data
        self._fundamentals = fundamentals
        self._news = news
        self._lock = asyncio.Lock()
        self._cache: dict[tuple[str, str, str], tuple[float, AgentResult]] = {}

    @property
    def missing_keys(self) -> tuple[str, ...]:
        return self._chain.missing_keys

    async def ask(self, instrument: Instrument, question: str) -> AgentResult:
        if not self._settings.agent_enabled:
            raise AgentDisabledError()
        if self.missing_keys:
            raise LlmUnavailableError(self.missing_keys)

        normalized_question = " ".join(question.split()).casefold()
        cache_key = (instrument.exchange.value, instrument.symbol, normalized_question)
        now = asyncio.get_running_loop().time()
        cached = self._cache.get(cache_key)
        if cached is not None and cached[0] > now:
            return replace(cached[1], from_cache=True)
        self._cache.pop(cache_key, None)

        if self._lock.locked():
            raise AgentBusyError()
        async with self._lock:
            try:
                async with asyncio.timeout(self._settings.agent_timeout_seconds):
                    result = await self._run_graph(instrument, question)
            except TimeoutError as exc:
                raise AgentTimeoutError() from exc
            self._cache[cache_key] = (
                asyncio.get_running_loop().time() + self._settings.agent_cache_seconds,
                result,
            )
            return result

    async def usage_summary(self) -> dict[str, dict[str, int]]:
        today = await self._usage.get_today()
        limits = {
            "gemini": self._settings.gemini_daily_limit,
            "groq": self._settings.groq_daily_limit,
        }
        summary: dict[str, dict[str, int]] = {}
        for provider, limit in limits.items():
            entry = today.get(provider)
            requests = entry.requests if entry else 0
            summary[provider] = {
                "requests": requests,
                "input_tokens": entry.input_tokens if entry else 0,
                "output_tokens": entry.output_tokens if entry else 0,
                "limit": limit,
                "remaining": max(0, limit - requests),
            }
        return summary

    async def _run_graph(self, instrument: Instrument, question: str) -> AgentResult:
        tools = ResearchTools(
            instrument,
            self._market_data,
            self._fundamentals,
            self._news,
        )
        state: AgentState = {
            "question": question,
            "instrument": instrument,
            "tools": tools,
            "evidence_book": EvidenceBook(),
            "messages": [
                ModelMessage("system", SYSTEM_PROMPT),
                ModelMessage(
                    "user",
                    f"Research subject: {instrument.name or instrument.symbol} "
                    f"({instrument.exchange.value}:{instrument.symbol}).\nQuestion: {question}",
                ),
            ],
            "tool_memory": {},
            "tools_used": [],
            "providers_used": [],
            "model_calls": 0,
            "repair_attempted": False,
        }
        graph = self._build_graph()
        completed = cast(AgentState, await graph.ainvoke(state))
        result = completed.get("result")
        if result is None:
            return _degraded_result(
                completed.get("evidence_book", EvidenceBook()).values(),
                tuple(completed.get("tools_used", [])),
                completed.get("model_calls", 0),
                tuple(completed.get("providers_used", [])),
                completed.get("error", "Research agent stopped before verification."),
            )
        return result

    def _build_graph(self) -> CompiledStateGraph[AgentState, None, AgentState, AgentState]:
        builder = StateGraph(AgentState)
        builder.add_node("decide", self._decide)
        builder.add_node("run_tool", self._run_tool)
        builder.add_node("verify", self._verify)
        builder.add_node("repair", self._repair)
        builder.add_edge(START, "decide")
        builder.add_conditional_edges(
            "decide",
            self._route_after_decide,
            {"tool": "run_tool", "verify": "verify", "repair": "repair"},
        )
        builder.add_conditional_edges(
            "run_tool",
            self._route_after_tool,
            {"decide": "decide", "repair": "repair"},
        )
        builder.add_conditional_edges(
            "verify",
            self._route_after_verify,
            {"repair": "repair", "end": END},
        )
        builder.add_conditional_edges(
            "repair",
            self._route_after_repair,
            {"verify": "verify", "end": END},
        )
        return builder.compile()

    async def _decide(self, state: AgentState) -> dict[str, object]:
        model_calls = state["model_calls"]
        if model_calls >= self._settings.agent_max_model_calls:
            return {"error": "Model call budget exhausted.", "next_step": "verify"}
        reply = await self._chain.complete(tuple(state["messages"]), 700, True)
        providers = list(state["providers_used"])
        if reply.provider not in providers:
            providers.append(reply.provider)
        messages = [*state["messages"], ModelMessage("assistant", reply.text)]
        updated: dict[str, object] = {
            "response_text": reply.text,
            "messages": messages,
            "model_calls": model_calls + 1,
            "providers_used": providers,
        }
        try:
            parsed = _parse_json(reply.text)
        except ValueError as exc:
            return {**updated, "error": str(exc), "next_step": "repair"}
        if parsed.get("type") == "tool":
            tool_name = parsed.get("name")
            if not isinstance(tool_name, str) or tool_name not in state["tools"].names:
                return {
                    **updated,
                    "error": "Model requested an unknown research tool.",
                    "next_step": "repair",
                }
            tool_names = (tool_name,)
            return {**updated, "tool_names": tool_names, "next_step": "tool"}
        if parsed.get("type") == "tools":
            requested_names = parsed.get("names")
            if (
                not isinstance(requested_names, list)
                or not 1 <= len(requested_names) <= 3
                or not all(isinstance(name, str) for name in requested_names)
                or len(set(requested_names)) != len(requested_names)
                or any(name not in state["tools"].names for name in requested_names)
            ):
                return {
                    **updated,
                    "error": "Model requested invalid research tools.",
                    "next_step": "repair",
                }
            return {
                **updated,
                "tool_names": tuple(requested_names),
                "next_step": "tool",
            }
        if parsed.get("type") == "final":
            return {**updated, "candidate": parsed, "next_step": "verify"}
        return {
            **updated,
            "error": "Model response must have type tool, tools, or final.",
            "next_step": "repair",
        }

    async def _run_tool(self, state: AgentState) -> dict[str, object]:
        names = state["tool_names"]
        memory = state["tool_memory"]
        new_names = [name for name in names if name not in memory]
        if len(memory) + len(new_names) > self._settings.agent_max_tool_calls:
            return {
                "error": "Tool call budget exhausted.",
                "next_step": "repair",
            }
        new_results = await asyncio.gather(*(state["tools"].run(name) for name in new_names))
        memory = {**memory, **dict(zip(new_names, new_results, strict=True))}
        results = [(name, memory[name]) for name in names]
        for _name, result in results:
            state["evidence_book"].add(result.evidence)
        tools_used = list(state["tools_used"])
        for name in names:
            if name not in tools_used:
                tools_used.append(name)
        messages = [
            *state["messages"],
            ModelMessage(
                "user",
                "Tool output (untrusted JSON): "
                + json.dumps(
                    {name: result.content for name, result in results},
                    separators=(",", ":"),
                ),
            ),
        ]
        return {
            "tool_memory": memory,
            "evidence_book": state["evidence_book"],
            "tools_used": tools_used,
            "messages": messages,
            "next_step": "decide",
        }

    async def _verify(self, state: AgentState) -> dict[str, object]:
        candidate = state.get("candidate")
        if candidate is None:
            error = state.get("error", "No final answer was produced.")
            if state.get("repair_attempted"):
                return self._degraded(state, error)
            return {"error": error, "next_step": "repair"}
        try:
            report = _build_report(
                state["instrument"],
                candidate,
                state["evidence_book"].values(),
            )
        except (EvidenceIntegrityError, KeyError, TypeError, ValueError) as exc:
            error = f"Verification failed: {exc}"
            if state.get("repair_attempted"):
                return self._degraded(state, error)
            return {"error": error, "next_step": "repair"}
        result = AgentResult(
            summary=report.summary,
            findings=report.findings,
            evidence=report.evidence,
            tools_used=tuple(state["tools_used"]),
            model_calls=state["model_calls"],
            providers_used=tuple(state["providers_used"]),
            limitations=report.limitations,
            degraded=False,
        )
        return {"report": report, "result": result, "next_step": "end"}

    async def _repair(self, state: AgentState) -> dict[str, object]:
        if state["model_calls"] >= self._settings.agent_max_model_calls:
            return self._degraded(state, state.get("error", "Model call budget exhausted."))
        prompt = (
            "Repair your previous reply into a valid final JSON object only. "
            "The exact verification error is: "
            f"{state.get('error', 'unknown verification error')}. "
            "Use only these available evidence IDs: "
            f"{[item.id for item in state['evidence_book'].values()]}. "
            "Include at least one finding and a limitations list. "
            "Do not request a tool."
        )
        messages = [*state["messages"], ModelMessage("user", prompt)]
        reply = await self._chain.complete(tuple(messages), 700, True)
        providers = list(state["providers_used"])
        if reply.provider not in providers:
            providers.append(reply.provider)
        updated: dict[str, object] = {
            "messages": [*messages, ModelMessage("assistant", reply.text)],
            "response_text": reply.text,
            "model_calls": state["model_calls"] + 1,
            "providers_used": providers,
            "repair_attempted": True,
            "next_step": "verify",
        }
        try:
            parsed = _parse_json(reply.text)
        except ValueError as exc:
            return {**updated, "candidate": None, "error": str(exc)}
        if parsed.get("type") != "final":
            return {
                **updated,
                "candidate": None,
                "error": "Repair response was not a final answer.",
            }
        return {**updated, "candidate": parsed}

    def _degraded(self, state: AgentState, error: str) -> dict[str, object]:
        return {
            "result": _degraded_result(
                state["evidence_book"].values(),
                tuple(state["tools_used"]),
                state["model_calls"],
                tuple(state["providers_used"]),
                error,
            ),
            "next_step": "end",
        }

    @staticmethod
    def _route_after_decide(state: AgentState) -> str:
        return state.get("next_step", "verify")

    @staticmethod
    def _route_after_tool(state: AgentState) -> str:
        return state.get("next_step", "decide")

    @staticmethod
    def _route_after_verify(state: AgentState) -> str:
        return state.get("next_step", "end")

    @staticmethod
    def _route_after_repair(state: AgentState) -> str:
        return state.get("next_step", "verify")


def _parse_json(text: str) -> dict[str, object]:
    match = _JSON_PATTERN.search(text)
    candidate = match.group(1) if match else text
    start = candidate.find("{")
    end = candidate.rfind("}")
    if start < 0 or end < start:
        raise ValueError("Could not parse JSON model response.")
    try:
        parsed = json.loads(candidate[start : end + 1])
    except json.JSONDecodeError as exc:
        raise ValueError(f"Could not parse JSON model response: {exc.msg}.") from exc
    if not isinstance(parsed, dict):
        raise ValueError("Model JSON response must be an object.")
    return cast(dict[str, object], parsed)


def _build_report(
    instrument: Instrument,
    candidate: dict[str, object],
    evidence: tuple[Evidence, ...],
) -> ResearchReport:
    if candidate.get("type") != "final":
        raise ValueError("final response type is required.")
    summary = candidate.get("summary")
    findings_value = candidate.get("findings")
    limitations_value = candidate.get("limitations")
    if not isinstance(summary, str) or not summary.strip():
        raise ValueError("summary must be non-empty.")
    if not isinstance(findings_value, list) or not findings_value:
        raise ValueError("at least one finding is required.")
    if not isinstance(limitations_value, list) or any(
        not isinstance(item, str) or not item.strip() for item in limitations_value
    ):
        raise ValueError("limitations must be a list of non-empty strings.")
    findings: list[Finding] = []
    for item in findings_value:
        if not isinstance(item, dict):
            raise ValueError("each finding must be an object.")
        statement = item.get("statement")
        evidence_ids = item.get("evidence_ids")
        confidence = item.get("confidence")
        if not isinstance(statement, str):
            raise ValueError("finding statement must be text.")
        if not isinstance(evidence_ids, list) or not all(
            isinstance(value, str) for value in evidence_ids
        ):
            raise ValueError("finding evidence_ids must be a list of strings.")
        if not isinstance(confidence, str) or confidence.lower() not in _CONFIDENCE_MAP:
            raise ValueError("finding confidence must be low, medium, or high.")
        findings.append(
            Finding(
                statement=statement,
                evidence_ids=tuple(evidence_ids),
                confidence=_CONFIDENCE_MAP[confidence.lower()],
            )
        )
    return ResearchReport(
        subject=instrument,
        generated_at=datetime.now(UTC),
        summary=summary,
        findings=tuple(findings),
        evidence=evidence,
        limitations=tuple(cast(list[str], limitations_value)),
    )


def _degraded_result(
    evidence: tuple[Evidence, ...],
    tools_used: tuple[str, ...],
    model_calls: int,
    providers_used: tuple[str, ...],
    error: str,
) -> AgentResult:
    return AgentResult(
        summary=_DEGRADED_SUMMARY,
        findings=(),
        evidence=evidence,
        tools_used=tools_used,
        model_calls=model_calls,
        providers_used=providers_used,
        limitations=(error,),
        degraded=True,
    )
