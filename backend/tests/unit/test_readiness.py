import asyncio

from stockk.application.use_cases.check_readiness import check_readiness


class HealthyProbe:
    name = "healthy"

    async def check(self) -> None:
        return None


class FailingProbe:
    name = "database"

    async def check(self) -> None:
        raise RuntimeError("private connection details")


def test_no_probes_is_ready() -> None:
    result = asyncio.run(check_readiness(()))

    assert result.ok is True
    assert result.checks == ()


def test_passing_probe_is_reported_as_ok() -> None:
    result = asyncio.run(check_readiness((HealthyProbe(),)))

    assert result.ok is True
    assert result.checks[0].name == "healthy"
    assert result.checks[0].status == "ok"


def test_failing_probe_is_reported_without_exception_text() -> None:
    result = asyncio.run(check_readiness((FailingProbe(),)))

    assert result.ok is False
    assert result.checks[0].name == "database"
    assert result.checks[0].status == "fail"
    assert "private connection details" not in repr(result)
