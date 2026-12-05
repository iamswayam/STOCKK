from datetime import UTC, date, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from stockk.application.ports.market_data import MarketDataProvider
from stockk.application.use_cases.get_price_history import GetPriceHistory
from stockk.application.use_cases.get_quote import GetQuote
from stockk.application.use_cases.get_technicals import (
    GetTechnicals,
    TechnicalsResult,
    TechnicalValue,
)
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.interfaces.api.dependencies import get_market_data_provider
from stockk.interfaces.api.schemas.market_data import (
    EvidenceResponse,
    PriceBarResponse,
    PriceHistoryResponse,
    QuoteResponse,
)
from stockk.interfaces.api.schemas.technicals import (
    BollingerResponse,
    IndicatorValueResponse,
    MacdResponse,
    MomentumIndicatorsResponse,
    RangeIndicatorsResponse,
    TechnicalsResponse,
    TrendIndicatorsResponse,
    VolatilityIndicatorsResponse,
)

router = APIRouter(prefix="/api/v1/instruments", tags=["market-data"])


@router.get("/{exchange}/{symbol}/quote", response_model=QuoteResponse)
async def get_quote(
    exchange: Exchange,
    symbol: str,
    provider: Annotated[MarketDataProvider, Depends(get_market_data_provider)],
) -> QuoteResponse:
    instrument = Instrument(symbol=symbol, exchange=exchange)
    result = await GetQuote(provider)(instrument)
    quote = result.quote
    return QuoteResponse(
        symbol=quote.instrument.symbol,
        exchange=quote.instrument.exchange.value,
        price=str(quote.price),
        previous_close=str(quote.previous_close),
        change=str(quote.change),
        change_percent=str(quote.change_percent),
        volume=quote.volume,
        as_of=quote.as_of,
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


@router.get("/{exchange}/{symbol}/history", response_model=PriceHistoryResponse)
async def get_price_history(
    exchange: Exchange,
    symbol: str,
    provider: Annotated[MarketDataProvider, Depends(get_market_data_provider)],
    start: Annotated[date | None, Query()] = None,
    end: Annotated[date | None, Query()] = None,
) -> PriceHistoryResponse:
    today = datetime.now(UTC).date()
    effective_end = end or today
    effective_start = start or effective_end - timedelta(days=89)
    instrument = Instrument(symbol=symbol, exchange=exchange)
    result = await GetPriceHistory(provider)(instrument, effective_start, effective_end)
    return PriceHistoryResponse(
        symbol=instrument.symbol,
        exchange=instrument.exchange.value,
        start=effective_start,
        end=effective_end,
        bars=tuple(
            PriceBarResponse(
                trading_date=bar.trading_date,
                open=str(bar.open),
                high=str(bar.high),
                low=str(bar.low),
                close=str(bar.close),
                volume=bar.volume,
            )
            for bar in result.bars
        ),
        source_provider=result.source.provider,
        retrieved_at=result.retrieved_at,
        from_cache=result.from_cache,
    )


@router.get("/{exchange}/{symbol}/technicals", response_model=TechnicalsResponse)
async def get_technicals(
    exchange: Exchange,
    symbol: str,
    provider: Annotated[MarketDataProvider, Depends(get_market_data_provider)],
) -> TechnicalsResponse:
    instrument = Instrument(symbol=symbol, exchange=exchange)
    result = await GetTechnicals(provider)(instrument)
    return _technicals_response(instrument, result)


def _indicator_value(value: TechnicalValue) -> IndicatorValueResponse:
    return IndicatorValueResponse(
        value=str(value.value) if value.value is not None else None,
        signal=value.signal,
        evidence_id=value.evidence_id,
    )


def _technicals_response(instrument: Instrument, result: TechnicalsResult) -> TechnicalsResponse:
    return TechnicalsResponse(
        symbol=instrument.symbol,
        exchange=instrument.exchange.value,
        trend=TrendIndicatorsResponse(
            sma20=_indicator_value(result.trend.sma20),
            sma50=_indicator_value(result.trend.sma50),
            sma200=_indicator_value(result.trend.sma200),
            price=_indicator_value(result.trend.price),
        ),
        momentum=MomentumIndicatorsResponse(
            rsi14=_indicator_value(result.momentum.rsi14),
            macd=MacdResponse(
                line=_indicator_value(result.momentum.macd_line),
                signal=_indicator_value(result.momentum.macd_signal),
                histogram=_indicator_value(result.momentum.macd_histogram),
            ),
        ),
        volatility=VolatilityIndicatorsResponse(
            bollinger=BollingerResponse(
                middle=_indicator_value(result.volatility.bollinger_middle),
                upper=_indicator_value(result.volatility.bollinger_upper),
                lower=_indicator_value(result.volatility.bollinger_lower),
                percent_b=_indicator_value(result.volatility.percent_b),
            ),
            atr14=_indicator_value(result.volatility.atr14),
        ),
        range=RangeIndicatorsResponse(
            high=_indicator_value(result.range.high),
            low=_indicator_value(result.range.low),
            pct_from_high=_indicator_value(result.range.pct_from_high),
            pct_from_low=_indicator_value(result.range.pct_from_low),
        ),
        bars_used=result.bars_used,
        as_of=result.as_of,
        from_cache=result.from_cache,
        source_provider=result.source_provider,
    )
