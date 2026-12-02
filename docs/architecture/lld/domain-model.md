# Domain Model

## Package map

| Package | Types | Responsibility |
|---|---|---|
| `domain.market` | `Exchange`, `Instrument`, `Quote`, `PriceBar`, `FundamentalsSnapshot` | Validated market values and incomplete fundamentals |
| `domain.news` | `NewsItem` | Headline, link, publisher, timestamp, and optional instrument only |
| `domain.evidence` | `SourceRef`, `Evidence`, evidence factories | Source provenance and deterministic, typed evidence |
| `domain.research` | `Confidence`, `Finding`, `ResearchReport` | Claims tied to evidence and checked report integrity |
| `domain` | `DomainError`, `InvalidValueError`, `EvidenceIntegrityError`, validation helpers | Domain-owned validation and errors |

```mermaid
classDiagram
    class Instrument {
        +String symbol
        +Exchange exchange
        +String key
    }
    class Quote
    class PriceBar
    class FundamentalsSnapshot
    class NewsItem
    class SourceRef
    class Evidence {
        +EvidenceKind kind
        +String id
        +as_dict()
    }
    class Finding {
        +String statement
        +Confidence confidence
        +String[] evidence_ids
    }
    class ResearchReport {
        +String summary
        +String[] cited_evidence_ids
        +unused_evidence
        +evidence_for(finding)
    }
    Instrument <-- Quote
    Instrument <-- PriceBar
    Instrument <-- FundamentalsSnapshot
    Instrument "0..1" <-- NewsItem
    Instrument "0..1" <-- Evidence : subject (none only for NEWS)
    SourceRef <-- Evidence
    ResearchReport "1" o-- "1..*" Finding
    ResearchReport "1" o-- "*" Evidence
    Finding --> "1..*" Evidence : cites by id
```

## Invariants

| Value | Invariants |
|---|---|
| `Instrument` | Stripped uppercase symbol with no whitespace; NSE/BSE exchange; optional Indian ISIN |
| `Quote` | Positive Decimal prices, non-negative integer volume, UTC timestamp |
| `PriceBar` | Positive Decimal OHLC, low/open/close/high ordering, non-negative integer volume |
| `FundamentalsSnapshot` | At least one present metric; all present metrics are finite Decimal values |
| `NewsItem` | Non-empty headline/publisher, HTTP(S) link, UTC publication time; no article body |
| `Evidence` | UTC times, one-line summary, unique sorted data keys and typed immutable values; missing subject is allowed only for `NEWS` |
| `Finding` | Non-empty statement, confidence, and one or more unique valid evidence IDs |
| `ResearchReport` | At least one finding; citations exist; evidence IDs unique; non-news evidence matches report subject; news may be instrument-specific or market-wide |

Money and ratios use `Decimal`; bool and float are rejected. Datetimes must be aware with a zero UTC offset. Currency is INR by convention and has no field. Domain code has no provider-specific tickers/API names, market calendars, I/O, or recommendation type.

## Evidence ID

Evidence IDs do not depend on the retrieval timestamp or summary. Normalize data entries into ascending key order and render each value using `str(value)` (Decimal uses its normal `str()` form; bool uses `True`/`False`; `None` uses `None`). The exact UTF-8 canonical string is:

```text
{kind.value}|{source.provider}|{subject.key}|{as_of.isoformat()}|{key1}={value1}|{key2}={value2}|...
```

For market-wide NEWS, the subject position is the literal token `MARKET`; all existing instrument-subject IDs are unchanged. The ID is `ev_` followed by the first 16 lowercase hexadecimal characters of SHA-256 over that canonical string. Equal canonical content produces equal IDs regardless of input data tuple order.
For empty data, the canonical string ends after the final `|`.

## No claim without evidence

Every `Finding` carries one or more evidence IDs. `ResearchReport` rejects IDs not present in its evidence tuple, duplicate evidence IDs, and non-news evidence about another instrument. Instrument-specific and market-wide NEWS can support reports for any subject. It exposes cited IDs, unused evidence, and the evidence backing a finding. Limitations record missing or incomplete data honestly.

In later stages, infrastructure adapters will normalize provider responses into these values and attach `SourceRef`; agents and application workflows will derive findings from supplied `Evidence`, compute indicators in code, and pass a validated report to the API. No provider SDK, network call, or article body belongs in this domain.
