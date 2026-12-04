from __future__ import annotations

import argparse
from datetime import datetime

from pydantic import ValidationError

from stockk.core.config import Settings, get_settings
from stockk.infrastructure.kotak.auth import (
    KotakStageError,
    create_client,
    login,
    login_niftybot,
    make_stage_failure,
)


def _report(stage: str, reason: str | None) -> None:
    if reason is None:
        print(f"{stage}: OK")
    else:
        print(f"{stage}: FAIL - {reason}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Kotak authentication only.")
    parser.add_argument("--method", choices=("sdk", "niftybot"), default="sdk")
    args = parser.parse_args()

    print(
        "Do not run while NiftyBot has an open trade. A second login may end its session. "
        "Press Enter to continue."
    )
    input()
    print(f"PC clock: {datetime.now().astimezone().isoformat()}")
    print("TOTP requires an accurate system clock.")

    client = None
    settings: Settings | None = None
    reported_stages: set[str] = set()

    def report(stage: str, reason: str | None) -> None:
        reported_stages.add(stage)
        _report(stage, reason)

    try:
        settings = get_settings()
        if args.method == "sdk":
            client = create_client(settings)
            login(client, settings, stage_callback=report)
        else:
            login_niftybot(settings, stage_callback=report)
    except KotakStageError as failure:
        if failure.stage not in reported_stages:
            report(failure.stage, failure.reason)
        return 1
    except ValidationError:
        if "login_totp" not in reported_stages:
            report("login_totp", "ConfigurationError; check the required KOTAK variables.")
        return 1
    except Exception as exc:
        if settings is None:
            report("login_totp", f"{type(exc).__name__}; unable to load backend settings.")
            return 1
        failure = make_stage_failure("login_totp", exc, settings, client=client)
        if failure.stage not in reported_stages:
            report(failure.stage, failure.reason)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
