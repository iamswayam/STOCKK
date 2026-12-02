# ADR 0009: Optional evidence subject

## Status

Accepted

## Context

News feeds can report market-wide events without identifying one instrument. Requiring an instrument would either discard useful headlines or attach them to a misleading subject. Existing instrument-specific evidence IDs must remain stable.

## Decision

- Allow `Evidence.subject` to be `None` only when `kind` is `NEWS`.
- Derive news evidence subjects only from `NewsItem.instrument`; a missing instrument represents market-wide news.
- Render the missing subject as the literal `MARKET` in the canonical evidence ID.
- Accept market-wide NEWS in reports for any subject; retain subject matching for non-news evidence.

## Consequences

Market-wide headlines can be cited without inventing an instrument association. Existing IDs with an instrument subject remain byte-for-byte unchanged. Consumers must handle a nullable NEWS subject and must not interpret `MARKET` as an instrument.
