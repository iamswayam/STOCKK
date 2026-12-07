from __future__ import annotations

import asyncio
import json
from datetime import UTC, date, datetime, tzinfo
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from stockk.agents.research_agent import ResearchAgent, _parse_json
from stockk.agents.tools import ResearchTools
from stockk.application.errors import (
    AgentTimeoutError,
    LlmInputTooLargeError,
    LlmRateLimitedError,
    LlmUnavailableError,
)
from stockk.application.ports.language_model import ModelMessage, ModelReply
from stockk.application.ports.market_data import Sourced
from stockk.bootstrap.app import create_app
from stockk.core.config import Settings
from stockk.domain.evidence.factories import from_quote
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.fundamentals import FundamentalsSnapshot
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.domain.market.price_bar import PriceBar
from stockk.domain.market.quote import Quote
from stockk.domain.news.news_item import NewsItem
from stockk.infrastructure.llm import usage as usage_module
from stockk.infrastructure.llm.chain import LanguageModelChain
from stockk.infrastructure.llm.usage import LlmUsageStore

NOW = datetime(2026, 12, 8, 10, 0, tzinfo=UTC)
SOURCE = SourceRef("synthetic", "https://example.test/data")
INSTRUMENT = Instrument("TCS", Exchange.NSE, name="Tata Consultancy Services")
QUOTE = Quote(INSTRUMENT, Decimal("100"), Decimal("98"), 500, NOW)


class FakeMarketData:
    name = "synthetic"

    def __init__(self) -> None:
        self.quote_calls = 0
        self.history_calls = 0

    async def get_quote(self, instrument: Instrument) -> Sourced[Quote]:
        self.quote_calls += 1
        return Sourced(
            Quote(instrument, QUOTE.price, QUOTE.previous_close, 500, NOW), SOURCE, NOW, False
        )

    async def get_price_history(
        self, instrument: Instrument, start: date, end: date
    ) -> Sourced[tuple[PriceBar, ...]]:
        self.history_calls += 1
        return Sourced((), SOURCE, NOW, False)


class FakeFundamentals:
    name = "synthetic"

    async def get_fundamentals(self, instrument: Instrument) -> Sourced[FundamentalsSnapshot]:
        snapshot = FundamentalsSnapshot(
            instrument,
            NOW,
            None,
            Decimal("100"),
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
        )
        return Sourced(snapshot, SOURCE, NOW, False)


class FakeNews:
    name = "synthetic"

    def __init__(self, title: str = "Market update") -> None:
        self.title = title

    async def get_news(
        self, instrument: Instrument | None, limit: int
    ) -> Sourced[tuple[NewsItem, ...]]:
        items = (NewsItem(self.title, "https://example.test/news", "Example", NOW, instrument),)
        return Sourced(items[:limit], SOURCE, NOW, False)


class ScriptedModel:
    name = "scripted"

    def __init__(self, *responses: str | Exception) -> None:
        self.responses = list(responses)
        self.calls: list[tuple[ModelMessage, ...]] = []

    async def complete(
        self,
        messages: tuple[ModelMessage, ...],
        max_output_tokens: int,
        want_json: bool,
    ) -> ModelReply:
        self.calls.append(messages)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return ModelReply(response, 12, 8, self.name)


def _final(evidence_id: str) -> str:
    return json.dumps(
        {
            "type": "final",
            "summary": "TCS has a recent quote.",
            "findings": [
                {
                    "statement": "The last observed price was 100.",
                    "evidence_ids": [evidence_id],
                    "confidence": "medium",
                }
            ],
            "limitations": [],
        }
    )


def _agent(
    tmp_path: Path,
    model: ScriptedModel,
    *,
    max_model_calls: int = 4,
    max_tool_calls: int = 6,
    missing_keys: tuple[str, ...] = (),
    timeout_seconds: int = 45,
) -> tuple[ResearchAgent, FakeMarketData]:
    market = FakeMarketData()
    usage = LlmUsageStore(tmp_path / "usage.sqlite")
    chain = LanguageModelChain(
        providers={model.name: model},
        order=(model.name,),
        daily_limits={model.name: 100},
        usage=usage,
        missing_keys=missing_keys,
    )
    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        market_data_cache_path=tmp_path / "market.sqlite",
        agent_max_model_calls=max_model_calls,
        agent_max_tool_calls=max_tool_calls,
        agent_timeout_seconds=timeout_seconds,
    )
    return (
        ResearchAgent(settings, chain, usage, market, FakeFundamentals(), FakeNews()),
        market,
    )


def test_parser_accepts_fenced_json() -> None:
    assert _parse_json('```json\n{"type":"tool","name":"quote"}\n```') == {
        "type": "tool",
        "name": "quote",
    }


def test_parser_accepts_prose_around_json() -> None:
    assert _parse_json('Result: {"type":"tool","name":"quote"} done')["name"] == "quote"


def test_parser_rejects_garbage() -> None:
    with pytest.raises(ValueError, match="Could not parse JSON"):
        _parse_json("not a JSON response")


@pytest.mark.anyio
async def test_graph_runs_tool_then_returns_cited_final(tmp_path: Path) -> None:
    evidence_id = from_quote(QUOTE, SOURCE, NOW).id
    model = ScriptedModel('{"type":"tool","name":"quote"}', _final(evidence_id))
    agent, market = _agent(tmp_path, model)

    result = await agent.ask(INSTRUMENT, "Summarize the latest quote")

    assert result.degraded is False
    assert result.findings[0].evidence_ids == (evidence_id,)
    assert result.tools_used == ("quote",)
    assert result.model_calls == 2
    assert market.quote_calls == 1


@pytest.mark.anyio
async def test_invalid_citation_is_repaired_once(tmp_path: Path) -> None:
    evidence_id = from_quote(QUOTE, SOURCE, NOW).id
    model = ScriptedModel(
        '{"type":"tool","name":"quote"}',
        _final("ev_0000000000000000"),
        _final(evidence_id),
    )
    agent, _ = _agent(tmp_path, model)

    result = await agent.ask(INSTRUMENT, "Summarize the latest quote")

    assert result.degraded is False
    assert result.model_calls == 3
    assert any("Verification failed:" in message.content for message in model.calls[-1])


@pytest.mark.anyio
async def test_invalid_citation_after_repair_returns_degraded_result(tmp_path: Path) -> None:
    model = ScriptedModel(
        '{"type":"tool","name":"quote"}',
        _final("ev_0000000000000000"),
        _final("ev_1111111111111111"),
    )
    agent, _ = _agent(tmp_path, model)

    result = await agent.ask(INSTRUMENT, "Summarize the latest quote")

    assert result.degraded is True
    assert result.summary == "Could not produce a fully cited answer"
    assert result.findings == ()
    assert len(result.evidence) == 1


@pytest.mark.anyio
async def test_model_call_budget_stops_at_configured_limit(tmp_path: Path) -> None:
    model = ScriptedModel(*['{"type":"tool","name":"quote"}'] * 5)
    agent, market = _agent(tmp_path, model, max_model_calls=4)

    result = await agent.ask(INSTRUMENT, "Summarize the latest quote")

    assert result.degraded is True
    assert result.model_calls == 4
    assert len(model.calls) == 4
    assert market.quote_calls == 1


@pytest.mark.anyio
async def test_tool_budget_stops_new_tools_but_allows_repair(tmp_path: Path) -> None:
    evidence_id = from_quote(QUOTE, SOURCE, NOW).id
    model = ScriptedModel(
        '{"type":"tool","name":"quote"}',
        '{"type":"tool","name":"fundamentals"}',
        _final(evidence_id),
    )
    agent, _ = _agent(tmp_path, model, max_tool_calls=1)

    result = await agent.ask(INSTRUMENT, "Summarize the latest quote")

    assert result.degraded is False
    assert result.tools_used == ("quote",)
    assert result.model_calls == 3


@pytest.mark.anyio
async def test_repeated_tool_is_served_from_run_memory(tmp_path: Path) -> None:
    evidence_id = from_quote(QUOTE, SOURCE, NOW).id
    model = ScriptedModel(
        '{"type":"tool","name":"quote"}',
        '{"type":"tool","name":"quote"}',
        _final(evidence_id),
    )
    agent, market = _agent(tmp_path, model)

    result = await agent.ask(INSTRUMENT, "Summarize the latest quote")

    assert result.tools_used == ("quote",)
    assert market.quote_calls == 1


@pytest.mark.anyio
async def test_research_tool_sanitizes_and_limits_news_titles(tmp_path: Path) -> None:
    title = "Headline\u0001" + ("x" * 200)
    tools = ResearchTools(INSTRUMENT, FakeMarketData(), FakeFundamentals(), FakeNews(title))

    result = await tools.run("news")
    payload = json.loads(result.content)
    headline = payload["data"]["headlines"][0]["title"]

    assert len(headline) == 160
    assert "\u0001" not in headline
    assert result.evidence[0].id in result.content


@pytest.mark.anyio
async def test_chain_falls_back_after_primary_rate_limit(tmp_path: Path) -> None:
    primary = ScriptedModel(LlmRateLimitedError(15))
    fallback = ScriptedModel("fallback response", "fallback again")
    usage = LlmUsageStore(tmp_path / "usage.sqlite")
    chain = LanguageModelChain(
        {"primary": primary, "fallback": fallback},
        ("primary", "fallback"),
        {"primary": 100, "fallback": 100},
        usage,
    )

    reply = await chain.complete((ModelMessage("user", "question"),), 20, True)
    second_reply = await chain.complete((ModelMessage("user", "question"),), 20, True)

    assert reply.provider == "scripted"
    assert second_reply.text == "fallback again"
    assert len(primary.calls) == 1
    assert len(fallback.calls) == 2
    today = await usage.get_today()
    assert today["primary"].requests == 1
    assert today["fallback"].requests == 2


@pytest.mark.anyio
async def test_chain_reports_unavailable_when_all_providers_fail(tmp_path: Path) -> None:
    provider = ScriptedModel(LlmUnavailableError())
    chain = LanguageModelChain(
        {"scripted": provider},
        ("scripted",),
        {"scripted": 100},
        LlmUsageStore(tmp_path / "usage.sqlite"),
    )

    with pytest.raises(LlmUnavailableError):
        await chain.complete((ModelMessage("user", "question"),), 20, True)


@pytest.mark.anyio
async def test_chain_rejects_input_over_6000_estimated_tokens(tmp_path: Path) -> None:
    model = ScriptedModel("should not run")
    chain = LanguageModelChain(
        {"scripted": model},
        ("scripted",),
        {"scripted": 100},
        LlmUsageStore(tmp_path / "usage.sqlite"),
    )

    with pytest.raises(LlmInputTooLargeError):
        await chain.complete((ModelMessage("user", "x" * 24_001),), 20, True)
    assert model.calls == []


@pytest.mark.anyio
async def test_wall_clock_budget_returns_clear_timeout_error(tmp_path: Path) -> None:
    class SlowModel(ScriptedModel):
        async def complete(
            self,
            messages: tuple[ModelMessage, ...],
            max_output_tokens: int,
            want_json: bool,
        ) -> ModelReply:
            await asyncio.sleep(5)
            return await super().complete(messages, max_output_tokens, want_json)

    agent, _ = _agent(tmp_path, SlowModel("unused"), timeout_seconds=1)

    with pytest.raises(AgentTimeoutError):
        await agent.ask(INSTRUMENT, "Summarize the latest quote")


@pytest.mark.anyio
async def test_chain_skips_provider_at_daily_soft_cap(tmp_path: Path) -> None:
    primary = ScriptedModel("should not run")
    fallback = ScriptedModel("fallback response")
    usage = LlmUsageStore(tmp_path / "usage.sqlite")
    for _ in range(90):
        await usage.record_request("primary")
    chain = LanguageModelChain(
        {"primary": primary, "fallback": fallback},
        ("primary", "fallback"),
        {"primary": 100, "fallback": 100},
        usage,
    )

    reply = await chain.complete((ModelMessage("user", "question"),), 20, True)

    assert reply.text == "fallback response"
    assert primary.calls == []


@pytest.mark.anyio
async def test_usage_counts_requests_and_tokens_by_ist_date(tmp_path: Path) -> None:
    usage = LlmUsageStore(tmp_path / "usage.sqlite")
    await usage.record_request("gemini")
    await usage.record_tokens("gemini", 13, 7)

    today = await usage.get_today()

    assert today["gemini"].requests == 1
    assert today["gemini"].input_tokens == 13
    assert today["gemini"].output_tokens == 7


@pytest.mark.anyio
async def test_usage_day_boundary_uses_india_time(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FrozenDateTime(datetime):
        current = datetime(2026, 12, 8, 18, 29, tzinfo=UTC)

        @classmethod
        def now(cls, tz: tzinfo | None = None) -> FrozenDateTime:
            value = cls.current.astimezone(tz) if tz is not None else cls.current
            return cls(
                value.year,
                value.month,
                value.day,
                value.hour,
                value.minute,
                value.second,
                value.microsecond,
                value.tzinfo,
            )

    monkeypatch.setattr(usage_module, "datetime", FrozenDateTime)
    usage = LlmUsageStore(tmp_path / "usage.sqlite")
    await usage.record_request("gemini")
    FrozenDateTime.current = datetime(2026, 12, 8, 18, 30, tzinfo=UTC)
    await usage.record_request("gemini")

    prior_day = await asyncio.to_thread(usage._get_day, date(2026, 12, 8))
    current_day = await usage.get_today()

    assert prior_day["gemini"].requests == 1
    assert current_day["gemini"].requests == 1


def _client_app(
    agent: ResearchAgent,
    market: FakeMarketData,
    tmp_path: Path,
) -> FastAPI:
    app = create_app(
        Settings(
            _env_file=None,  # type: ignore[call-arg]
            environment="test",
            market_data_cache_path=tmp_path / "market.sqlite",
        ),
        market_data_provider=market,
        readiness_probes=(),
        fundamentals_provider=FakeFundamentals(),
        news_provider=FakeNews(),
    )
    app.state.research_agent = agent
    return app


@pytest.mark.anyio
async def test_agent_endpoint_returns_cited_response_shape(tmp_path: Path) -> None:
    evidence_id = from_quote(QUOTE, SOURCE, NOW).id
    model = ScriptedModel('{"type":"tool","name":"quote"}', _final(evidence_id))
    agent, market = _agent(tmp_path, model)
    app = _client_app(agent, market, tmp_path)
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://testserver",
    ) as client:
        response = await client.post(
            "/api/v1/agent/ask",
            json={
                "exchange": "NSE",
                "symbol": "TCS",
                "question": "Summarize the latest quote",
            },
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["findings"][0]["evidence_ids"] == [evidence_id]
    assert payload["evidence"][0]["id"] == evidence_id
    assert payload["disclaimer"] == "Research aid, not investment advice."
    assert payload["degraded"] is False


@pytest.mark.anyio
async def test_agent_endpoint_validates_question_and_exchange(tmp_path: Path) -> None:
    model = ScriptedModel()
    agent, market = _agent(tmp_path, model)
    app = _client_app(agent, market, tmp_path)
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://testserver",
    ) as client:
        short_question = await client.post(
            "/api/v1/agent/ask",
            json={"exchange": "NSE", "symbol": "TCS", "question": "hi"},
        )
        unknown_exchange = await client.post(
            "/api/v1/agent/ask",
            json={"exchange": "XYZ", "symbol": "TCS", "question": "A valid question"},
        )

    assert short_question.status_code == 422
    assert unknown_exchange.status_code == 422
    assert model.calls == []


@pytest.mark.anyio
async def test_agent_endpoint_cache_avoids_second_model_run(tmp_path: Path) -> None:
    evidence_id = from_quote(QUOTE, SOURCE, NOW).id
    model = ScriptedModel('{"type":"tool","name":"quote"}', _final(evidence_id))
    agent, market = _agent(tmp_path, model)
    app = _client_app(agent, market, tmp_path)
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://testserver",
    ) as client:
        request = {
            "exchange": "NSE",
            "symbol": "TCS",
            "question": "Summarize the latest quote",
        }
        first = await client.post("/api/v1/agent/ask", json=request)
        second = await client.post(
            "/api/v1/agent/ask",
            json={**request, "question": "  SUMMARIZE the latest quote  "},
        )

    assert first.status_code == second.status_code == 200
    assert second.json()["from_cache"] is True
    assert len(model.calls) == 2
    assert market.quote_calls == 1


@pytest.mark.anyio
async def test_concurrent_agent_request_returns_problem_429(tmp_path: Path) -> None:
    evidence_id = from_quote(QUOTE, SOURCE, NOW).id

    class BlockingModel(ScriptedModel):
        def __init__(self) -> None:
            super().__init__('{"type":"tool","name":"quote"}', _final(evidence_id))
            self.started = asyncio.Event()
            self.release = asyncio.Event()

        async def complete(
            self,
            messages: tuple[ModelMessage, ...],
            max_output_tokens: int,
            want_json: bool,
        ) -> ModelReply:
            if not self.calls:
                self.started.set()
                await self.release.wait()
            return await super().complete(messages, max_output_tokens, want_json)

    model = BlockingModel()
    agent, market = _agent(tmp_path, model)
    app = _client_app(agent, market, tmp_path)
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://testserver",
    ) as client:
        first = asyncio.create_task(
            client.post(
                "/api/v1/agent/ask",
                json={
                    "exchange": "NSE",
                    "symbol": "TCS",
                    "question": "Summarize the latest quote",
                },
            )
        )
        await model.started.wait()
        second = await client.post(
            "/api/v1/agent/ask",
            json={
                "exchange": "NSE",
                "symbol": "INFY",
                "question": "Summarize another quote",
            },
        )
        model.release.set()
        first_response = await first

    assert second.status_code == 429
    assert second.headers["content-type"].startswith("application/problem+json")
    assert second.json()["detail"] == "Agent is busy"
    assert first_response.status_code == 200


@pytest.mark.anyio
async def test_missing_model_keys_returns_clear_503_and_usage_is_available(
    tmp_path: Path,
) -> None:
    app = create_app(
        Settings(
            _env_file=None,  # type: ignore[call-arg]
            environment="test",
            market_data_cache_path=tmp_path / "market.sqlite",
        ),
        market_data_provider=FakeMarketData(),
        readiness_probes=(),
        fundamentals_provider=FakeFundamentals(),
        news_provider=FakeNews(),
    )
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://testserver",
    ) as client:
        answer = await client.post(
            "/api/v1/agent/ask",
            json={
                "exchange": "NSE",
                "symbol": "TCS",
                "question": "Summarize the latest quote",
            },
        )
        usage = await client.get("/api/v1/agent/usage")

    assert answer.status_code == 503
    assert answer.headers["content-type"].startswith("application/problem+json")
    assert "GEMINI_API_KEY" in answer.json()["detail"]
    assert "GROQ_API_KEY" in answer.json()["detail"]
    assert usage.status_code == 200
    assert usage.json()["providers"]["gemini"]["limit"] == 500
