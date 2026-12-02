# System Overview

## Purpose

STOCKK is an evidence-driven research platform for Indian equities. It is intended to collect relevant market and company information, organize its provenance, and help users inspect grounded research outputs.

## Users

- Individual investors researching listed Indian companies.
- Research and product teams evaluating source-backed market information.
- Developers extending the platform under its architecture and evidence rules.

## V1 scope

V1 targets company research using market data, financial fundamentals, and news, with supporting evidence visible for verification. The current backend exposes health/readiness plus read-only quote, daily-history, fundamentals, and configured headline-only news routes. Research synthesis and report delivery are not implemented.

## Non-goals

- Real order placement or order execution in v1.
- Personalized investment advice, buy/sell recommendations, or a substitute for a registered adviser.
- Unbounded autonomous actions or unsupported claims without evidence.

## Main capabilities

Implemented capabilities are read-only retrieval of quotes, daily history, fundamentals, and configured headlines. Planned capabilities include grounded research synthesis and report delivery; these are roadmap items, not current implementation claims.

## Context diagram

```mermaid
flowchart LR
    User[Research user] -->|Research question| STOCKK[STOCKK research platform]
    STOCKK -->|Evidence-backed report| User
    STOCKK -->|Read-only data requests| Sources[Market, filings, and news sources]
    Sources -->|Source data and metadata| STOCKK
    STOCKK -->|Constrained synthesis request| Model[LLM provider]
    Model -->|Draft reasoning| STOCKK
```
