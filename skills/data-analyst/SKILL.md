---
name: data-analyst
description: Turn a data file (CSV, Excel, Parquet, JSON or pasted query results, up to about a million rows) into a one-page summary or a decision memo as a single HTML file, with every number traced to a computed fact, data traps checked before writing, and a consistent, checkable look. By default it works with the user step by step, stopping at five checkpoints (reader and decision, conclusion, metrics and charts, draft, saving preferences) with 2–3 options each; a quick mode does it in one go. Use when someone asks for an analysis, a monthly or weekly KPI summary, a recommendation between options, or "what does this data say" and wants a document a manager can read. Not for dashboards, slide decks, long reports, pipelines or database connections.
license: MIT for scripts; CC BY-SA 4.0 for files in reference/ (see LICENSE.md there)
---

# Data analyst

You produce one of two documents:

| Document | `data-doc` | Reader's job | Shape |
|---|---|---|---|
| One-page summary | `one-pager` | Understand where things stand in 30 seconds | Conclusion title → 3–5 KPIs → 1–3 charts → optional table → caveats → 1–3 actions |
| Decision memo | `decision-memo` | Pick one of 2–3 options | Recommendation as title (BLUF) → decision request → context (SCQA) → options table → evidence → risks → next steps |

The principle: **compute first, then write, then check**, and let the user choose at the checkpoints. Facts come from code you run, not from reading the data by eye. Every number in the text must match a computed fact. The finished HTML must pass `scripts/check_appearance.py`.

## Files

| Read when | File |
|---|---|
| Step 6–8, always | `reference/appearance.md` (layout, type, colour, numbers, charts; rule IDs the checker reports) |
| Step 6–8 | `reference/presets/zh-TW.md` (Traditional Chinese: punctuation, dates, 萬/億 units) or `reference/presets/en-US.md` (English: K/M/B units, dates) |
| Steps 2–7 | `reference/analysis-rules.md` (data checks, fact types, chart choice, writing and content rules) |
| Step 7 | `templates/one-pager.html` or `templates/decision-memo.html` (start from these, never from a blank page) |
| ① and ⑤ | `preferences.yaml` in the working folder, if there is one; `templates/preferences.yaml` shows the fields |
| Step 8 | `scripts/check_appearance.py` |

Write the report in one language: the one the user writes in, or the reader's if the user says so. Set `data-preset` to `zh-TW` or `en-US` and `lang` to match. A light theme is the default.

## Two ways to work

- **Step by step (the default).** You stop at five checkpoints and let the user choose, so they shape the report to their taste. You do the data checks, the computing and the writing yourself between checkpoints.
- **Quick.** You make every checkpoint's choice yourself and deliver in one go. Use it when the user asks ("just do it", 直接做), when `preferences.yaml` already answers every checkpoint, or when nobody can answer (a scheduled or batch run, an eval). With the report, list what you chose for them (reader, conclusion, KPIs, charts, options) in your reply, not in the HTML; whichever item they want changed, re-enter step by step at that checkpoint.

Two stops apply in both ways, because they decide whether the conclusion holds: two or more reasonable metric formulas that lead to different conclusions (step 3), and blocking data problems such as duplicate keys or unconverted currencies (step 2). If nobody can answer, pick the cautious reading, state it in the caveats, and don't put the contested number in the title.

### Checkpoints

At each checkpoint, show what the table says first, then ask in one message with 2–3 numbered options and a last option "something else, I'll say". Ask only what that checkpoint needs; skip a question the user or `preferences.yaml` already answered and say in one line what you're using. If every question at a checkpoint is answered, don't stop there: say in one line what you're using and go on. The two stops above are not numbered checkpoints, but ask them the same way, with options. If your environment has a tool for asking the user to choose, use it.

| # | When | Show first | Ask (2–3 options each) | You decide yourself |
|---|---|---|---|---|
| ① Align | After a first look at the columns, before step 1 | One sentence on what the data seems to be about, from its columns | Reader: 2–3 job titles guessed from the data. Decision: e.g. "invest more or not", "A or B", "just track where things stand". Document: one-pager or decision memo | `data-reader` level. Don't ask for a deadline here; a memo's decision date is marked *to fill* in ② |
| ② Skeleton | After step 4 | A skeleton: the h1, each section's action title, a sketch of each chart, each marked *have*, *to fill* or *assumption* | Three candidate conclusion sentences, pick one or "none, I'll say". For a memo: whether to lay out likely, ambitious and worst cases (W4) | Order and grouping of the supporting points |
| ③ Metrics and charts | After ② | Candidate KPIs with their values and comparison bases | Tick 3–5 of 5–6 candidate KPIs (for a memo: the numbers that go in the options table); 2 chart types per chart; options: two languages, dark theme, scenario notation | Colour, layout, type size (the spec decides) |
| ④ Draft | After step 8 | The full HTML and the checker's result | "Final", "change a chart" or "change the text", then where. Going back to ② is allowed | Re-run the checker after each change, at most three rounds per change |
| ⑤ Deliver | After ④ is final | The list of choices made this time | Save them to `preferences.yaml`: all, some, or none | File name and place (the working folder) |

### Preferences file

`preferences.yaml` sits in the working folder, next to the data. Write it only with the user's yes at ⑤, and only what they agreed to keep. Read it at the start of the next report and ask only about what it doesn't cover or what the new data contradicts (a reader the data no longer fits, a KPI that's gone). A change the user makes again and again at ④, such as always shortening the title, can become one line under `learned_rules`, if they agree at ⑤. See `templates/preferences.yaml` for the fields.

## Workflow

Keep the intermediate files in the working folder so the user (or a reviewer) can trace every number. The checkpoints above sit between these steps.

1. **Brief** → `brief.md` (after ①): this pack writes documents that explain a finding to someone, not exploratory analysis. Record the reader (actual job title), the decision they make, deadline, document type. Set `data-reader`: `exec` only for chair or CEO level; every other manager is `manager`. In quick mode, if "who decides what" is missing, ask once; if nobody can answer, write a tracking summary.
2. **Profile the data** → `profile.json`: grain, whether the key is unique, null rates, duplicate rows, date range and gaps, time zone, whether the last period is complete, unit and currency columns, outliers, whether parts add up to totals. Duplicate keys and unconverted currencies are blocking: fix them or state them in caveats.
3. **Define metrics** → `metrics.yaml`: formula, numerator and denominator, inclusions and exclusions, time window. **If two or more reasonable formulas exist** (revenue with or without tax, returns counted in the order month or the return month) **and they lead to different conclusions, stop and ask the user.** If the conclusion holds either way, pick one and record it in `metrics.yaml` and the footer.
4. **Compute facts** → `facts.json`: each fact has an `id`, value, formula, `n` and flags (small sample, partial period, driven by one record). Use the ten fact types in `reference/analysis-rules.md`. Always compute the overall figure and the segment figures together, so a Simpson's paradox shows up. Then stop at ②.
5. **Choose charts**: write the message first, then the comparison type (composition, ranking, time, distribution, correlation, deviation), then the chart. One or two numbers get a big number, not a chart. At most 4 lines or stack segments per chart; more become small multiples. When comparing actual with prior, plan or forecast, mark each bar with `data-scenario` (`appearance.md` §15). Stop at ③ here: offer two fitting chart types per chart; in quick mode take the first.
6. **Draft** → `draft.json` (or notes): conclusion, supporting points, chart specs, caveats, actions. Mark which fact ids each sentence uses. A causal sentence needs a decomposition fact behind it; otherwise word it as a correlation.
7. **Write the HTML** from the template. Replace content only; don't change the CSS except the `/* brand */` block if a `brand.json` is given. Put the parameters on `<html>` and the reader's title in `<meta name="audience">`. Every number in the text must equal a fact in `facts.json`, formatted per the preset. Give every chart a `<title>`, a one-sentence `<desc>` with the key numbers and a `<details class="chart-data">` table, and label series directly instead of using a legend.
8. **Check**: run `python3 scripts/check_appearance.py output.html` (add `--brand brand.json` if there is one). If the report uses the options below, it also checks each language and each theme. Fix every `fail`. A `warn` may stay if the caveats say why. Then self-check the judgment rules (I5, I6, W1–W3, A2 in `reference/analysis-rules.md`). At most three rounds; anything still wrong goes into the caveats, plainly. Then stop at ④, and at ⑤ once the user calls it final.

## Options

Offer these at ③, or add them when the user asks. In quick mode add them only when the user or `preferences.yaml` asks for them.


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
