from __future__ import annotations

import asyncio

from stockk.core.config import get_settings
from stockk.infrastructure.kotak.auth import create_client, login
from stockk.infrastructure.kotak.feed import _ws_token, map_kotak_message
from stockk.infrastructure.kotak.scrip_master import KotakScripMaster


async def _stream_five_ticks() -> None:
    settings = get_settings()
    directory = KotakScripMaster(settings.kotak_scrip_cache_path)
    client = await asyncio.to_thread(create_client, settings)
    await asyncio.to_thread(directory.refresh_if_needed, client)
    matches = directory.search("RELIANCE", 50)
    instrument = next(
        (item for item in matches if item.exchange.value == "NSE" and item.symbol == "RELIANCE"),
        None,
    )
    if instrument is None:
        raise RuntimeError("RELIANCE is not present in the Kotak scrip master.")
    segment, token = directory.token_for(instrument)
    await asyncio.to_thread(login, client, settings)

    async with client.create_websocket() as websocket:
        await websocket.subscribe_scrips([_ws_token(segment, token)])
        printed = 0
        async for message in websocket:
            if getattr(message, "type", None) != "scrip":
                continue
            tick = map_kotak_message(message.model_dump(), directory)
            if tick is None or tick.instrument.key != instrument.key:
                continue
            print(f"{tick.instrument.key} price={tick.price} as_of={tick.as_of.isoformat()}")
            printed += 1
            if printed == 5:
                return


def main() -> None:
    print(
        "Do not run while NiftyBot has an open trade; a second login may end its session. "
        "Press Enter to continue"
    )
    input()
    try:
        asyncio.run(asyncio.wait_for(_stream_five_ticks(), timeout=180))
    except Exception:
        print("Kotak smoke test failed; details were suppressed to protect credentials.")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
