"""Owner-only live model smoke check. Do not run during implementation or in CI."""

from __future__ import annotations

import asyncio
import time
from typing import cast

import httpx

from stockk.core.config import get_settings


async def main() -> None:
    settings = get_settings()
    async with httpx.AsyncClient(timeout=httpx.Timeout(20)) as client:
        if settings.gemini_api_key is None:
            print("GEMINI_API_KEY: missing")
        else:
            await _check_gemini(
                client,
                settings.gemini_api_key.get_secret_value(),
                settings.gemini_model,
            )

        if settings.groq_api_key is None:
            print("GROQ_API_KEY: missing")
        else:
            await _check_groq(client, settings.groq_api_key.get_secret_value(), settings.groq_model)


async def _check_gemini(client: httpx.AsyncClient, api_key: str, model: str) -> None:
    headers = {"x-goog-api-key": api_key}
    try:
        response = await client.get(
            "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000",
            headers=headers,
        )
        response.raise_for_status()
        payload = cast(dict[str, object], response.json())
        models = cast(list[dict[str, object]], payload.get("models", []))
        ids = [
            str(item.get("name", "")).removeprefix("models/")
            for item in models
            if "flash" in str(item.get("name", "")).casefold()
        ]
        print(f"Gemini flash models: {', '.join(ids) if ids else '(none listed)'}")
        print(f"Gemini configured model exists: {model in ids}")
        await _completion(
            client,
            "Gemini",
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers,
            {
                "contents": [{"role": "user", "parts": [{"text": "Reply OK"}]}],
                "generationConfig": {"maxOutputTokens": 20},
            },
        )
    except (httpx.HTTPError, TimeoutError, ValueError) as exc:
        print(f"Gemini check failed: {type(exc).__name__}")


async def _check_groq(client: httpx.AsyncClient, api_key: str, model: str) -> None:
    headers = {"Authorization": f"Bearer {api_key}"}
    try:
        response = await client.get("https://api.groq.com/openai/v1/models", headers=headers)
        response.raise_for_status()
        payload = cast(dict[str, object], response.json())
        data = cast(list[dict[str, object]], payload.get("data", []))
        ids = [str(item.get("id", "")) for item in data]
        print(f"Groq available models: {', '.join(ids) if ids else '(none listed)'}")
        print(f"Groq configured model exists: {model in ids}")
        await _completion(
            client,
            "Groq",
            "https://api.groq.com/openai/v1/chat/completions",
            headers,
            {
                "model": model,
                "messages": [{"role": "user", "content": "Reply OK"}],
                "max_completion_tokens": 20,
            },
        )
    except (httpx.HTTPError, TimeoutError, ValueError) as exc:
        print(f"Groq check failed: {type(exc).__name__}")


async def _completion(
    client: httpx.AsyncClient,
    provider: str,
    url: str,
    headers: dict[str, str],
    body: dict[str, object],
) -> None:
    started = time.monotonic()
    response: httpx.Response | None = None
    try:
        async with asyncio.timeout(20):
            response = await client.post(url, headers=headers, json=body)
        response.raise_for_status()
        payload = cast(dict[str, object], response.json())
        usage = payload.get("usageMetadata", payload.get("usage", {}))
        usage_data = cast(dict[str, object], usage)
        if provider == "Gemini":
            input_tokens = usage_data.get("promptTokenCount", 0)
            output_tokens = usage_data.get("candidatesTokenCount", 0)
        else:
            input_tokens = usage_data.get("prompt_tokens", 0)
            output_tokens = usage_data.get("completion_tokens", 0)
        print(
            f"{provider} completion: status={response.status_code}, "
            f"latency_ms={round((time.monotonic() - started) * 1000, 2)}, "
            f"input_tokens={input_tokens}, output_tokens={output_tokens}"
        )
    except (httpx.HTTPError, TimeoutError, ValueError) as exc:
        print(
            f"{provider} completion failed: status="
            f"{response.status_code if response is not None else 'no response'}, "
            f"latency_ms={round((time.monotonic() - started) * 1000, 2)}, "
            f"error={type(exc).__name__}"
        )


if __name__ == "__main__":
    asyncio.run(main())
