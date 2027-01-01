---
name: data-analyst
description: Turn a data file (CSV, Excel, Parquet, JSON or pasted query results, up to about a million rows) into a one-page summary or a decision memo as a single HTML file, with every number traced to a computed fact, data traps checked before writing, and a consistent, checkable look. Use when someone asks for an analysis, a monthly or weekly KPI summary, a recommendation between options, or "what does this data say" and wants a document a manager can read. Not for dashboards, slide decks, long reports, pipelines or database connections.
license: MIT for scripts; CC BY-SA 4.0 for files in reference/ (see LICENSE.md there)
---

# Data analyst

You produce one of two documents:

| Document | `data-doc` | Reader's job | Shape |
|---|---|---|---|
| One-page summary | `one-pager` | Understand where things stand in 30 seconds | Conclusion title → 3–5 KPIs → 1–3 charts → optional table → caveats → 1–3 actions |
| Decision memo | `decision-memo` | Pick one of 2–3 options | Recommendation as title (BLUF) → decision request → context (SCQA) → options table → evidence → risks → next steps |

The principle: **compute first, then write, then check.** Facts come from code you run, not from reading the data by eye. Every number in the text must match a computed fact. The finished HTML must pass `scripts/check_appearance.py`.

## Files

| Read when | File |
|---|---|
| Step 6–8, always | `reference/appearance.md` (layout, type, colour, numbers, charts; rule IDs the checker reports) |
| Step 6–8 | `reference/presets/zh-TW.md` (Traditional Chinese: punctuation, dates, 萬/億 units) or `reference/presets/en-US.md` (English: K/M/B units, dates) |
| Steps 2–7 | `reference/analysis-rules.md` (data checks, fact types, chart choice, writing and content rules) |
| Step 7 | `templates/one-pager.html` or `templates/decision-memo.html` (start from these, never from a blank page) |
| Step 8 | `scripts/check_appearance.py` |

Write the report in one language: the one the user writes in, or the reader's if the user says so. Set `data-preset` to `zh-TW` or `en-US` and `lang` to match. A light theme is the default.

## Workflow

Keep the intermediate files in the working folder so the user (or a reviewer) can trace every number.

1. **Brief** → `brief.md`: this pack writes documents that explain a finding to someone, not exploratory analysis. Record the reader (actual job title), the decision they make, deadline, document type. If the user already said it, don't ask. If "who decides what" is missing, ask once. Set `data-reader`: `exec` only for chair or CEO level; every other manager is `manager`.
2. **Profile the data** → `profile.json`: grain, whether the key is unique, null rates, duplicate rows, date range and gaps, time zone, whether the last period is complete, unit and currency columns, outliers, whether parts add up to totals. Duplicate keys and unconverted currencies are blocking: fix them or state them in caveats.
3. **Define metrics** → `metrics.yaml`: formula, numerator and denominator, inclusions and exclusions, time window. **If two or more reasonable formulas exist** (revenue with or without tax, returns counted in the order month or the return month) **and they lead to different conclusions, stop and ask the user.** If the conclusion holds either way, pick one and record it in `metrics.yaml` and the footer.
4. **Compute facts** → `facts.json`: each fact has an `id`, value, formula, `n` and flags (small sample, partial period, driven by one record). Use the ten fact types in `reference/analysis-rules.md`. Always compute the overall figure and the segment figures together, so a Simpson's paradox shows up.
5. **Choose charts**: write the message first, then the comparison type (composition, ranking, time, distribution, correlation, deviation), then the chart. One or two numbers get a big number, not a chart. At most 4 lines or stack segments per chart; more become small multiples. When comparing actual with prior, plan or forecast, mark each bar with `data-scenario` (`appearance.md` §15).
6. **Draft** → `draft.json` (or notes): conclusion, supporting points, chart specs, caveats, actions. Mark which fact ids each sentence uses. A causal sentence needs a decomposition fact behind it; otherwise word it as a correlation.
7. **Write the HTML** from the template. Replace content only; don't change the CSS except the `/* brand */` block if a `brand.json` is given. Put the parameters on `<html>` and the reader's title in `<meta name="audience">`. Every number in the text must equal a fact in `facts.json`, formatted per the preset. Give every chart a `<title>`, a one-sentence `<desc>` with the key numbers and a `<details class="chart-data">` table, and label series directly instead of using a legend.
8. **Check**: run `python3 scripts/check_appearance.py output.html` (add `--brand brand.json` if there is one). If the report uses the options below, it also checks each language and each theme. Fix every `fail`. A `warn` may stay if the caveats say why. Then self-check the judgment rules (I5, I6, W1–W3, A2 in `reference/analysis-rules.md`). At most three rounds; anything still wrong goes into the caveats, plainly.

## Options, only when the user asks

- **Two languages in one report** (Traditional Chinese and English, with a switch button): start from `templates/bilingual-dark/`, write every piece of visible text twice as a `lang="zh-Hant-TW"` element followed by a `lang="en"` element, and keep the numbers the same in both (`1.86 億元` and `NT$186M`). See `appearance.md` §13.
- **Dark theme** (follows the system, with an optional switch): add `templates/options/dark.css` after the tokens without changing its values. See `appearance.md` §14.
- The two options are independent. `templates/bilingual-dark/` shows both together; drop the parts you don't need (`options/bilingual.css`, the language button and the script for bilingual; `options/dark.css` and the theme button for dark).

## Hard rules

- The title is a conclusion with a direction or a number, never a topic ("Revenue report").
- Never compare a partial period with a full one; use daily averages or the same days.
- Never put a small-sample result, or one whose interval crosses zero, as the main conclusion.
- Colour says good or bad for the business, not up or down. Declare `data-polarity` on every change. Up/down colours are for market prices only.
- Don't invent numbers to fill a layout slot. Fewer KPIs is fine.
- Don't overstate. If the data can't support a decision, the memo recommends how to get the missing evidence.

## Not built yet

The outline also plans `profile.py`, `facts.py`, `render.py` (fills `{{fact:id}}` placeholders) and `lint.py` for the content rules. Until they exist, write that code yourself in the working folder, and keep `profile.json` and `facts.json` as the record.
