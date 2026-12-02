from typing import Protocol


class ReadinessProbe(Protocol):
    name: str

    async def check(self) -> None: ...
