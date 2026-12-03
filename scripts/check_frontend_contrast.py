from __future__ import annotations

import re
from pathlib import Path


TOKEN_FILE = (
    Path(__file__).resolve().parents[1]
    / "frontend"
    / "src"
    / "shared"
    / "theme"
    / "tokens.css"
)
BACKGROUNDS = ("bg", "surface", "surface-2")
TEXT_COLORS = ("ink", "ink-muted", "accent", "gain", "loss", "warning")


def luminance(color: str) -> float:
    channels = [int(color[index : index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [
        channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
        for channel in channels
    ]
    return sum(value * weight for value, weight in zip(linear, (0.2126, 0.7152, 0.0722), strict=True))


def contrast(foreground: str, background: str) -> float:
    high, low = sorted((luminance(foreground), luminance(background)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def parse_theme(content: str, theme: str) -> dict[str, str]:
    match = re.search(
        rf":root\[data-theme='{theme}'\]\s*\{{([^}}]+)\}}",
        content,
    )
    if match is None:
        raise ValueError(f"Missing {theme} token block in {TOKEN_FILE}.")
    return dict(re.findall(r"--color-([\w-]+):\s*(#[0-9a-fA-F]{6})", match.group(1)))


def check_theme(theme: str, colors: dict[str, str]) -> list[str]:
    failures: list[str] = []
    ratios = {
        f"{foreground} on {background}": contrast(
            colors[foreground],
            colors[background],
        )
        for foreground in TEXT_COLORS
        for background in BACKGROUNDS
    }
    border_ratios = {
        f"border on {background}": contrast(colors["border"], colors[background])
        for background in BACKGROUNDS
    }
    focus_ratios = {
        f"focus on {background}": contrast(colors["focus"], colors[background])
        for background in BACKGROUNDS
    }
    gold_ratios = {
        f"gold on {background}": contrast(colors["accent-gold"], colors[background])
        for background in BACKGROUNDS
    }
    print(f"{theme.title()} theme:")
    print(f"  Small text minimum: {min(ratios.values()):.2f}:1 (required 4.5:1)")
    print(f"  Border minimum: {min(border_ratios.values()):.2f}:1 (required 3:1)")
    print(f"  Focus minimum: {min(focus_ratios.values()):.2f}:1 (required 3:1)")
    print(f"  Gold accent minimum: {min(gold_ratios.values()):.2f}:1 (decorative, required 3:1)")
    failures.extend(
        f"{theme}: {name} has {ratio:.2f}:1; requires 4.5:1"
        for name, ratio in ratios.items()
        if ratio < 4.5
    )
    failures.extend(
        f"{theme}: {name} has {ratio:.2f}:1; requires 3:1"
        for group in (border_ratios, focus_ratios, gold_ratios)
        for name, ratio in group.items()
        if ratio < 3
    )
    return failures


def main() -> int:
    content = TOKEN_FILE.read_text(encoding="utf-8")
    failures = [
        failure
        for theme in ("light", "dark")
        for failure in check_theme(theme, parse_theme(content, theme))
    ]
    if failures:
        raise SystemExit("\n".join(failures))
    print("All measured text and UI token combinations meet their contrast thresholds.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
