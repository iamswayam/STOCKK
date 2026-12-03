# Low-Level Design

Low-level designs document the concrete contracts and behavior of a module when that module is built.

- [Backend architecture skeleton](./backend-skeleton.md) — package map, import rules, extension guidance, and the health-route flow.
- [Core and API foundations](./core-and-api-foundations.md) — settings, logging, request IDs, problem mapping, and readiness.
- [Domain model](./domain-model.md) — immutable market/news values, evidence IDs, and research citation invariants.
- [Market data](./market-data.md) — provider port, Yahoo adapter, throttling, SQLite cache, and read-only routes.
- [Fundamentals and news](./fundamentals-and-news.md) — sourced snapshot/news ports, safe feed parsing, cache TTLs, and shared Yahoo throttling.
- [Frontend design system](./frontend-design-system.md) — tokens, typography, accessibility, theme, and display conventions.
