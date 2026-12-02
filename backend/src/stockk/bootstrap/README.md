# Bootstrap

The composition root creates settings, configures logging, and wires the FastAPI application.
It assembles the shared Yahoo market-data/fundamentals chain, configured RSS provider, and local SQLite readiness probe.
Provider behavior and business rules remain in infrastructure and application respectively.
