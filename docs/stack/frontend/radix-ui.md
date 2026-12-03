# Radix UI Primitives

## Purpose

Radix UI provides keyboard and accessibility behavior for compact control groups and tooltips.

## Where used

- `frontend/src/shared/ui/controls/ToggleGroup.tsx`
- `frontend/src/shared/ui/controls/Tooltip.tsx`

## How configured

Only the Toggle Group and Tooltip primitives are used in F1. STOCKK owns their styling with CSS
Modules and design tokens; no component kit is included.

## Introduced in stage

F1, versions recorded in `frontend/package-lock.json`.

## Gotchas

Use the primitives' keyboard and labeling contracts; do not replace them with mouse-only controls.
