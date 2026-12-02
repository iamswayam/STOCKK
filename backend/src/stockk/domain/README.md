# Domain

Owns immutable market, news, evidence, and research value objects with validated invariants.
Allowed imports: Python standard library and other `stockk.domain` modules.
Forbidden imports: other STOCKK layers and all third-party frameworks or libraries.

`market/` contains instruments, quotes, price bars, and fundamentals; `news/` stores headlines and links only.
`evidence/` defines provenance and deterministic citations; `research/` enforces evidence-backed findings.
