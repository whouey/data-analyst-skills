---
name: data-analyst
description: Turn a data file (CSV, Excel, Parquet, JSON or pasted query results, up to about a million rows) into a one-page summary or a decision memo as a single HTML file in Traditional Chinese and English (switchable in the page) with light and dark themes, with every number traced to a computed fact, data traps checked before writing, and a consistent, checkable look. Use when someone asks for an analysis, a monthly or weekly KPI summary, a recommendation between options, or "what does this data say" and wants a document a manager can read. Not for dashboards, slide decks, long reports, pipelines or database connections.
license: MIT for scripts; CC BY-SA 4.0 for files in reference/ (see LICENSE.md there)
---

# Data analyst

You produce one of two documents:

| Document | `data-doc` | Reader's job | Shape |
|---|---|---|---|
| One-page summary | `one-pager` | Understand where things stand in 30 seconds | Conclusion title → 3–5 KPIs → 1–3 charts → optional table → caveats → 1–3 actions |
| Decision memo | `decision-memo` | Pick one of 2–3 options | Recommendation as title (BLUF) → decision request → context (SCQA) → options table → evidence → risks → next steps |

Every report is one file with **both Traditional Chinese and English** (the reader switches with a button) and **light and dark themes** (following the system by default). Numbers, charts and layout are shared; only the words are written twice.

The principle: **compute first, then write, then check.** Facts come from code you run, not from reading the data by eye. Every number in the text must match a computed fact. The finished HTML must pass `scripts/check_appearance.py`.

## Files

| Read when | File |
|---|---|
| Step 6–8, always | `reference/appearance.md` (layout, type, colour, numbers, charts; rule IDs the checker reports) |
| Step 6–8 | `reference/presets/zh-TW.md` (Chinese half: punctuation, dates, 萬/億 units) and `reference/presets/en-US.md` (English half: K/M/B units, dates) |
| Steps 2–7 | `reference/analysis-rules.md` (data checks, fact types, chart choice, writing and content rules) |
| Step 7 | `templates/one-pager.html` or `templates/decision-memo.html` (start from these, never from a blank page) |
| Step 8 | `scripts/check_appearance.py` |

The language pair is `zh-TW` (primary) + `en-US`. Sections 13 and 14 of `appearance.md` say how to mark the two languages and the dark theme.

## Workflow

Keep the intermediate files in the working folder so the user (or a reviewer) can trace every number.

1. **Brief** → `brief.md`: reader (actual job title), the decision they make, deadline, document type. If the user already said it, don't ask. If "who decides what" is missing, ask once. Set `data-reader`: `exec` only for chair or CEO level; every other manager is `manager`.
2. **Profile the data** → `profile.json`: grain, whether the key is unique, null rates, duplicate rows, date range and gaps, time zone, whether the last period is complete, unit and currency columns, outliers, whether parts add up to totals. Duplicate keys and unconverted currencies are blocking: fix them or state them in caveats.
3. **Define metrics** → `metrics.yaml`: formula, numerator and denominator, inclusions and exclusions, time window. **If two or more reasonable formulas exist** (revenue with or without tax, returns counted in the order month or the return month) **and they lead to different conclusions, stop and ask the user.** If the conclusion holds either way, pick one and record it in `metrics.yaml` and the footer.
4. **Compute facts** → `facts.json`: each fact has an `id`, value, formula, `n` and flags (small sample, partial period, driven by one record). Use the ten fact types in `reference/analysis-rules.md`. Always compute the overall figure and the segment figures together, so a Simpson's paradox shows up.
5. **Choose charts**: write the message first, then the comparison type (composition, ranking, time, distribution, correlation, deviation), then the chart.
6. **Draft** → `draft.json` (or notes): conclusion, supporting points, chart specs, caveats, actions. Mark which fact ids each sentence uses. A causal sentence needs a decomposition fact behind it; otherwise word it as a correlation.
7. **Write the HTML** from the template. Replace content only; keep the CSS, the toggle buttons and the toggle script (change only the `/* brand */` and `/* brand-dark */` blocks if a `brand.json` is given). Put the parameters on `<html>` (`data-langs="zh-TW en-US"`, `data-title-en`) and the reader's title in two `<meta name="audience">` tags, one per language. Write every piece of visible text twice, as a `lang="zh-Hant-TW"` element followed by a `lang="en"` element. Every number in both languages must equal a fact in `facts.json`, formatted per each preset (`1.86 億元` and `NT$186M`).
8. **Check**: run `python3 scripts/check_appearance.py output.html` (add `--brand brand.json` if there is one). It checks both languages in both themes, plus that the two languages pair up and carry the same numbers. Fix every `fail`. A `warn` may stay if the caveats say why. Then self-check the judgment rules (I5, I6, W1–W3, A2 in `reference/analysis-rules.md`). At most three rounds; anything still wrong goes into the caveats, plainly.

## Hard rules

- The title is a conclusion with a direction or a number, never a topic ("Revenue report").
- Never compare a partial period with a full one; use daily averages or the same days.
- Never put a small-sample result, or one whose interval crosses zero, as the main conclusion.
- Colour says good or bad for the business, not up or down. Declare `data-polarity` on every change. Up/down colours are for market prices only.
- Don't invent numbers to fill a layout slot. Fewer KPIs is fine.
- Don't overstate. If the data can't support a decision, the memo recommends how to get the missing evidence.

## Not built yet

The outline also plans `profile.py`, `facts.py`, `render.py` (fills `{{fact:id}}` placeholders) and `lint.py` for the content rules. Until they exist, write that code yourself in the working folder, and keep `profile.json` and `facts.json` as the record.
