from stockk.domain.market.instrument import Exchange, Instrument


def to_yahoo_symbol(instrument: Instrument) -> str:
    suffix = ".NS" if instrument.exchange is Exchange.NSE else ".BO"
    return f"{instrument.symbol}{suffix}"
