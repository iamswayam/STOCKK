from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

from stockk.application.ports.readiness import ReadinessProbe


@dataclass(frozen=True)
class ProbeStatus:
    name: str
    status: Literal["ok", "fail"]


@dataclass(frozen=True)
class ReadinessResult:
    ok: bool
    checks: tuple[ProbeStatus, ...]


async def check_readiness(probes: Iterable[ReadinessProbe]) -> ReadinessResult:
    checks: list[ProbeStatus] = []
    for probe in probes:
        try:
            await probe.check()
        except Exception:
            checks.append(ProbeStatus(name=probe.name, status="fail"))
        else:
            checks.append(ProbeStatus(name=probe.name, status="ok"))
    statuses = tuple(checks)
    return ReadinessResult(
        ok=all(check.status == "ok" for check in statuses),
        checks=statuses,
    )
