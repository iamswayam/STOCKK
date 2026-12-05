from decimal import Decimal
from typing import Annotated, cast

from fastapi import APIRouter, Depends, Query, Request

from stockk.application.errors import ExternalServiceUnavailableError
from stockk.application.ports.fundamentals import FundamentalsProvider
from stockk.application.ports.instrument_directory import InstrumentDirectory
from stockk.application.ports.news import NewsProvider
from stockk.application.use_cases.get_fundamentals import GetFundamentals
from stockk.application.use_cases.get_news import GetNews, NewsResult
from stockk.core.config import Settings
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.interfaces.api.dependencies import (
    get_fundamentals_provider,
    get_news_provider,
    get_settings,
)
from stockk.interfaces.api.schemas.fundamentals_news import (
    FundamentalsResponse,
    NewsItemResponse,
    NewsResponse,
)
from stockk.interfaces.api.schemas.market_data import EvidenceResponse

router = APIRouter(prefix="/api/v1", tags=["fundamentals-news"])


@router.get(
    "/instruments/{exchange}/{symbol}/fundamentals",
    response_model=FundamentalsResponse,
)
async def get_fundamentals(
    exchange: Exchange,
    symbol: str,
    provider: Annotated[FundamentalsProvider, Depends(get_fundamentals_provider)],
) -> FundamentalsResponse:
    instrument = Instrument(symbol=symbol, exchange=exchange)
    result = await GetFundamentals(provider)(instrument)
    snapshot = result.snapshot
    return FundamentalsResponse(
        symbol=instrument.symbol,
        exchange=instrument.exchange.value,
        as_of=snapshot.as_of,
        period_end=snapshot.period_end,
        market_cap=_decimal_string(snapshot.market_cap),
        pe_ratio=_decimal_string(snapshot.pe_ratio),
        pb_ratio=_decimal_string(snapshot.pb_ratio),
        eps=_decimal_string(snapshot.eps),
        dividend_yield=_decimal_string(snapshot.dividend_yield),
        roe=_decimal_string(snapshot.roe),
        debt_to_equity=_decimal_string(snapshot.debt_to_equity),
        revenue=_decimal_string(snapshot.revenue),
        net_income=_decimal_string(snapshot.net_income),
        missing_fields=snapshot.missing_fields,
        from_cache=result.from_cache,
        evidence=EvidenceResponse(
            id=result.evidence.id,
            kind=result.evidence.kind.value,
            summary=result.evidence.summary,
            source_provider=result.evidence.source.provider,
            as_of=result.evidence.as_of,
            retrieved_at=result.retrieved_at,
        ),
    )


@router.get(
    "/instruments/{exchange}/{symbol}/news",
    response_model=NewsResponse,
    response_model_exclude_none=True,
)
async def get_instrument_news(
    request: Request,
    exchange: Exchange,
    symbol: str,
    provider: Annotated[NewsProvider, Depends(get_news_provider)],
    settings: Annotated[Settings, Depends(get_settings)],
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
) -> NewsResponse:
    if not _news_is_configured(settings):
        return NewsResponse(items=(), configured=False)
    instrument = _instrument_for_news(request, Instrument(symbol=symbol, exchange=exchange))
    result = await GetNews(provider)(instrument, limit)
    return _news_response(provider, result)


@router.get("/news", response_model=NewsResponse, response_model_exclude_none=True)
async def get_market_news(
    provider: Annotated[NewsProvider, Depends(get_news_provider)],
    settings: Annotated[Settings, Depends(get_settings)],
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
) -> NewsResponse:
    if not _news_is_configured(settings):
        return NewsResponse(items=(), configured=False)
    result = await GetNews(provider)(None, limit)
    return _news_response(provider, result)


def _news_response(provider: NewsProvider, result: NewsResult) -> NewsResponse:
    return NewsResponse(
        configured=True,
        items=tuple(
            NewsItemResponse(
                title=item.title,
                url=item.url,
                publisher=item.publisher,
                published_at=item.published_at,
                evidence_id=evidence.id,
            )
            for item, evidence in zip(result.items, result.evidences, strict=True)
        ),
        source_provider=provider.name,
        retrieved_at=result.retrieved_at,
        from_cache=result.from_cache,
    )


def _news_is_configured(settings: Settings) -> bool:
    return settings.news_source == "gdelt" or (
        settings.news_source == "rss" and bool(settings.news_feed_urls)
    )


def _instrument_for_news(request: Request, instrument: Instrument) -> Instrument:
    directory = cast(InstrumentDirectory, request.app.state.instrument_directory)
    try:
        matches = directory.search(instrument.symbol, 50)
    except ExternalServiceUnavailableError:
        return instrument
    return next(
        (match for match in matches if match.key == instrument.key and match.name),
        instrument,
    )


def _decimal_string(value: Decimal | None) -> str | None:
    return str(value) if value is not None else None
