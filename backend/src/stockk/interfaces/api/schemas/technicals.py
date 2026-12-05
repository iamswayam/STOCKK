from datetime import date

from pydantic import BaseModel


class IndicatorValueResponse(BaseModel):
    value: str | None
    signal: str
    evidence_id: str | None


class TrendIndicatorsResponse(BaseModel):
    sma20: IndicatorValueResponse
    sma50: IndicatorValueResponse
    sma200: IndicatorValueResponse
    price: IndicatorValueResponse


class MacdResponse(BaseModel):
    line: IndicatorValueResponse
    signal: IndicatorValueResponse
    histogram: IndicatorValueResponse


class MomentumIndicatorsResponse(BaseModel):
    rsi14: IndicatorValueResponse
    macd: MacdResponse


class BollingerResponse(BaseModel):
    middle: IndicatorValueResponse
    upper: IndicatorValueResponse
    lower: IndicatorValueResponse
    percent_b: IndicatorValueResponse


class VolatilityIndicatorsResponse(BaseModel):
    bollinger: BollingerResponse
    atr14: IndicatorValueResponse


class RangeIndicatorsResponse(BaseModel):
    high: IndicatorValueResponse
    low: IndicatorValueResponse
    pct_from_high: IndicatorValueResponse
    pct_from_low: IndicatorValueResponse


class TechnicalsResponse(BaseModel):
    symbol: str
    exchange: str
    trend: TrendIndicatorsResponse
    momentum: MomentumIndicatorsResponse
    volatility: VolatilityIndicatorsResponse
    range: RangeIndicatorsResponse
    bars_used: int
    as_of: date | None
    from_cache: bool
    source_provider: str
