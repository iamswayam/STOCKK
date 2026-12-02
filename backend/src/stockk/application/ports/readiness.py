from typing import Protocol


class ReadinessProbe(Protocol):
    @property
    def name(self) -> str: ...

    async def check(self) -> None: ...
