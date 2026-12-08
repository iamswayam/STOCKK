# Infrastructure

Contains external data adapters, shared cache behavior, and later persistence adapters.
Each concrete cache adapter owns its serialization and storage.
Allowed imports: Python standard library, `stockk.application`, and `stockk.domain`.
Forbidden imports: agents and interfaces; LangChain adapters belong only here.
