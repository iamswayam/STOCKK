from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from stockk.application.ports.readiness import ReadinessProbe
from stockk.application.use_cases.check_readiness import check_readiness
from stockk.interfaces.api.dependencies import get_readiness_probes

router = APIRouter()


@router.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "healthy"}


@router.get("/ready")
async def readiness_check(
    probes: Annotated[tuple[ReadinessProbe, ...], Depends(get_readiness_probes)],
) -> JSONResponse:
    result = await check_readiness(probes)
    return JSONResponse(
        status_code=200 if result.ok else 503,
        content={
            "status": "ready" if result.ok else "not_ready",
            "checks": {check.name: check.status for check in result.checks},
        },
    )
