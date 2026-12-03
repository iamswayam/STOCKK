from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "frontend" / "src" / "shared" / "api" / "openapi.json"


def render_openapi(document: dict[str, Any]) -> str:
    return json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def write_openapi(document: dict[str, Any], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_openapi(document), encoding="utf-8", newline="\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export the backend OpenAPI contract.")
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output path (defaults to the frontend's committed API snapshot).",
    )
    args = parser.parse_args(argv)

    from stockk.main import app

    write_openapi(app.openapi(), args.output.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
