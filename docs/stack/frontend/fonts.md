# Self-hosted Fonts

## Purpose

Variable font files provide editorial display type, readable interface text, and compact evidence IDs.

## Where used

- `frontend/src/shared/theme/fonts.css`
- Fontsource variable packages in `frontend/package.json`

## How configured

Source Serif 4, Source Sans 3, and Source Code Pro are installed locally through Fontsource. The
font CSS is imported into the app bundle, limited to Latin, and uses `font-display: swap`. App code
uses only `--font-display`, `--font-ui`, and `--font-code` tokens.

## Introduced in stage

F1, versions recorded in `frontend/package-lock.json`.

## Gotchas

The browser must not request Google Fonts or any remote font host. Numeric columns use tabular
lining figures; a family without the glyph feature falls back to system sans-serif numerals.
