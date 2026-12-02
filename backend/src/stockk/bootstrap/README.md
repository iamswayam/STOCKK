# Bootstrap

The composition root creates settings, configures logging, and wires the FastAPI application.
It assembles the market-data provider chain and registers the local SQLite readiness probe.
Provider behavior and business rules remain in infrastructure and application respectively.
