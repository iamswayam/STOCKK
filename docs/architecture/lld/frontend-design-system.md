# Frontend Design System

## Direction and color tokens

The interface uses a restrained financial-newspaper tone: warm paper or deep ink, hairline rules,
generous whitespace, serif display type, quiet controls, and a sparing gold accent. It avoids
gradients, glass effects, and neon.

| Token | Light — Paper | Dark — Midnight ink |
|---|---|---|
| `--color-bg` | `#FAF8F3` | `#0E1116` |
| `--color-surface` | `#FFFFFF` | `#151A21` |
| `--color-surface-2` | `#F3F0E8` | `#1B212A` |
| `--color-border` | `#8A857A` | `#6B7480` |
| `--color-ink` | `#1B1A17` | `#ECE9E2` |
| `--color-ink-muted` | `#66625A` | `#9C9A93` |
| `--color-accent` | `#22406A` | `#9DB8DE` |
| `--color-accent-gold` | `#9C7A2E` | `#C9A55A` |
| `--color-gain` | `#1B7A4B` | `#43B581` |
| `--color-loss` | `#B0372E` | `#EE6A5F` |
| `--color-warning` | `#8A6414` | `#D9A441` |

`--color-focus` uses the theme accent. The contrast script measures text colors on each surface
and border, focus, and gold colors against each surface. Minimum measured ratios:

| Theme | Small text minimum | Border minimum | Focus minimum | Gold minimum |
|---|---:|---:|---:|---:|
| Light | 4.69:1 | 3.23:1 | 9.18:1 | 3.52:1 |
| Dark | 5.29:1 | 3.42:1 | 7.97:1 | 6.95:1 |

Text combinations meet 4.5:1 and UI boundaries and focus indicators meet 3:1. The script checks
gain, loss, warning, accent, ink, and muted ink on all three surfaces. Gold is decorative and also
meets 3:1. These values are verified by `scripts/check_frontend_contrast.py`, not inferred.

## Typography and numbers

- `--font-display`: Source Serif 4 Variable for headings, wordmark, and hero figures.
- `--font-ui`: Source Sans 3 Variable for controls, body copy, and tables.
- `--font-code`: Source Code Pro Variable for evidence IDs.
- Fontsource provides only the Latin subset, with `font-display: swap`; the rupee sign falls back
  to the platform's system font because it is outside the bundled subset.
- Base text is 16px, with fluid `clamp()` display, heading, and base sizes.
- Numeric displays use `font-variant-numeric: tabular-nums lining-nums`; price, change, and timestamp
  components opt in through the shared `.numeric` class.
- API decimal strings stay strings until formatting. Rupees use `en-IN` grouping; amounts can be
  shown in crores (`1 Cr = 10^7`); fractions are converted to percentages; ratios use `×`.
- Missing values display an em dash with an accessible “not available” label. Absolute times use
  `Asia/Kolkata` and an explicit IST label; relative times include an absolute-time tooltip.

## Layout and components

Spacing uses a 4px grid. Controls use 4px and 8px radii. Borders provide elevation, with a subtle
card shadow only in light mode. The watchlist is one column below 620px, two columns through 960px,
and three columns above 960px. The shell remains usable from 360px to wide desktop layouts.

Shared UI consists of buttons, cards, badges, skeletons, toggle groups, tooltips, empty and error
states, and price, change, and timestamp displays. CSS Modules scope component styles; CSS custom
properties in `tokens.css` define the theme.

## Accessibility and theme behavior

The shell has semantic header, navigation, main, and footer landmarks plus a keyboard-visible
skip-to-content link. Focus rings appear in both themes. Reduced-motion preferences disable smooth
scrolling and shorten transitions. Radix Toggle Group and Tooltip provide keyboard and ARIA
behavior. Gain and loss use a triangle, explicit signed values, and color; color is never the only
signal.

Light, Dark, or System is saved under `stockk.theme.v1` when local storage is available. The inline
script in `index.html` resolves the stored preference and system color scheme before first paint.
The React provider keeps the preference in sync and degrades to in-memory behavior if storage is
unavailable.
