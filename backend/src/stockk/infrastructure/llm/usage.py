from __future__ import annotations

import asyncio
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

_IST = ZoneInfo("Asia/Kolkata")


@dataclass(frozen=True, slots=True)
class ProviderUsage:
    provider: str
    requests: int
    input_tokens: int
    output_tokens: int


class LlmUsageStore:
    def __init__(self, path: Path) -> None:
        self._path = path

    async def record_request(self, provider: str) -> None:
        today = datetime.now(_IST).date()
        await asyncio.to_thread(self._write, today, provider, 0, 0, True)

    async def record_tokens(self, provider: str, input_tokens: int, output_tokens: int) -> None:
        today = datetime.now(_IST).date()
        await asyncio.to_thread(
            self._write,
            today,
            provider,
            input_tokens,
            output_tokens,
            False,
        )

    async def get_today(self) -> dict[str, ProviderUsage]:
        today = datetime.now(_IST).date()
        return await asyncio.to_thread(self._get_day, today)

    def _write(
        self,
        today: date,
        provider: str,
        input_tokens: int,
        output_tokens: int,
        request: bool,
    ) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self._path, timeout=5) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS llm_usage (
                    day_ist TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    requests INTEGER NOT NULL,
                    input_tokens INTEGER NOT NULL,
                    output_tokens INTEGER NOT NULL,
                    PRIMARY KEY (day_ist, provider)
                )
                """
            )
            connection.execute(
                """
                INSERT INTO llm_usage (
                    day_ist, provider, requests, input_tokens, output_tokens
                ) VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(day_ist, provider) DO UPDATE SET
                    requests = requests + excluded.requests,
                    input_tokens = input_tokens + excluded.input_tokens,
                    output_tokens = output_tokens + excluded.output_tokens
                """,
                (today.isoformat(), provider, int(request), input_tokens, output_tokens),
            )

    def _get_day(self, today: date) -> dict[str, ProviderUsage]:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self._path, timeout=5) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS llm_usage (
                    day_ist TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    requests INTEGER NOT NULL,
                    input_tokens INTEGER NOT NULL,
                    output_tokens INTEGER NOT NULL,
                    PRIMARY KEY (day_ist, provider)
                )
                """
            )
            rows = connection.execute(
                """
                SELECT provider, requests, input_tokens, output_tokens
                FROM llm_usage WHERE day_ist = ?
                """,
                (today.isoformat(),),
            ).fetchall()
        return {
            provider: ProviderUsage(provider, requests, input_tokens, output_tokens)
            for provider, requests, input_tokens, output_tokens in rows
        }
