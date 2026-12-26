# Preset: en-US (English, United States conventions)

The English half of a bilingual report follows this file; the checker reads `en-US.json`, and the two must match. Rules that are only about Chinese (Z1–Z4) don't apply.

## Language

- `lang="en"` on every English element. Plain business English, sentence case for headings, no ALL CAPS.
- Write every number that the Chinese version writes in digits as digits too (`4 quarters`), so B2 can compare them.

## Font

The report has one font stack for both languages (the primary preset's). For an English-only document:

```css
font-family: "Segoe UI", Roboto, "Helvetica Neue", Arial, "Noto Sans TC", "PingFang TC", "Microsoft JhengHei", sans-serif;
line-height: 1.5;
```

## Money (F1, F7)

- Use `K`, `M`, `B` (or `thousand`, `million`, `billion`) with a currency prefix: `NT$186M`, `US$1.2M`, `£9.01M`. Never `萬` or `億`.
- No bare `$`: write `NT$` or `US$` so the currency is never ambiguous.
- Three significant figures in KPIs (`NT$186M`, `94.2K`).

## Percent and change

- One decimal: `12.4%`. Differences between percentages: `3.2 percentage points` (or `pp` in tables).
- KPIs and tables: `▲ 2.7%`, `▼ 1.5%`, `— 0.0%`, colour by good or bad as in appearance.md §5.1.
- Body text: `up 2.7% YoY`, `down 1.5% MoM`.

## Dates (F6)

- Body: `Oct 3, 2026`; months and periods: `Jul 2025 to Sep 2026`, `Q3 2026` or `2026 Q3` on chart axes.
- Not `10/3/2026`, not ISO dates in the body, no Chinese date characters.

## Headings (H1, H2)

- h1: a conclusion with a number or a direction word, 80 characters at most, not ending with "summary", "report", "analysis", "overview", "dashboard", "update" or "review".
- h2: a conclusion sentence, 60 characters at most.

## Length (L3)

Body word limits: one-pager 380 words (exec 220), decision memo 760 words.

## KPI basis words (K2)

`YoY`, `MoM`, `QoQ`, `vs budget`, `vs target`, `vs last year`, `of goal`.

## Footer (M5)

`Source:`, `Period:`, `Generated:`, `Definitions:`, in that order.

## Exec readers (M6)

`exec` only for the CEO, chair, president, managing director or the board. Everyone else is `manager`.
