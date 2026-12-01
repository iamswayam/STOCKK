from fastapi import FastAPI

app = FastAPI(
    title="STOCKK API",
    description="Agentic AI platform for Indian stock market research",
    version="0.1.0",
)


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "healthy"}