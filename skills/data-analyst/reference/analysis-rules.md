# Analysis rules v0

How to go from data to an evidenced conclusion and an action. `appearance.md` covers how the document looks; this file covers what it says.

Rules marked **auto** are meant to be checked by code. `check_appearance.py` does not check them yet; until a content linter exists, the agent checks them itself. Rules marked **judge** always need reading.

## 1. Data checks (step 2)

| Check | What to look for | Blocking? |
|---|---|---|
| Grain and key | One row per what? Is the key unique? | Duplicate keys: yes |
| Duplicates | Identical rows, or same id and timestamp (export retries) | Yes, until removed or explained |
| Nulls | Null rate per column; are nulls concentrated in one group (not at random)? | If the nulls bias the answer |
| Dates | Range, gaps, time zone of timestamps vs. where the business runs | Partial last period: compare like with like |
| Units and currency | Currency column, a unit change mid-series (thousands → units) | Unconverted currency: yes |
| Outliers | Single records with a large share of a total | Report with and without |
| Reconciliation | Parts add up to the total (0.5% tolerance) | If they don't, say why |

## 2. Fact types (step 4)

Ten types. Each fact records its value, formula, `n` and flags.

1. Period change (MoM, YoY)
2. Comparison with a baseline (budget, target, prior period)
3. Top contributors to a change
4. Composition (share of total)
5. Trend slope
6. Anomaly
7. Segment difference, always computed together with the overall figure (Simpson check)
8. Correlation
9. Progress to target
10. Sample size and confidence interval

## 3. Chart choice (step 5)

Message first, then comparison type, then chart.

| Comparison | Chart |
|---|---|
| Time | Line (many points) or column (few periods) |
| Ranking of items | Horizontal bar, sorted |
| Composition | Stacked bar or a single bar; pie only with five or fewer parts and never over time |
| Deviation (actual vs. plan, change bridge) | Waterfall or bars coloured good/bad |
| Distribution | Dot plot or histogram |
| Correlation | Scatter |

## 4. Content rules

| ID | Rule | Check | Level |
|---|---|---|---|
| N1 | Every number in the text comes from a computed fact (years and dates excepted) | auto | error |
| N2 | Every fact can be recomputed from the raw data to the same value (0.5% tolerance) | auto | error |
| N3 | Percentages and rates have an explicit denominator and period | auto | error |
| N4 | Parts add up to the total (0.5% tolerance) | auto | error |
| N5 | One comparison uses one unit and one currency | auto | error |
| N6 | A partial period is not compared directly with a full period | auto | error |
| C1 | Chart type fits the comparison type (no pie for time series, pie ≤ 5 slices) | auto | error |
| C2 | Bar value axes start at zero; a line axis that doesn't is marked | auto | error |
| C3 | One highlight colour per chart, on the series the conclusion is about | auto | warning |
| C4 | Charts with the same unit use the same scale | auto | warning |
| C5 | More than 7 categories: sort and group the rest as "Other" | auto | warning |
| I1 | Each conclusion cites at least 1 fact; a causal sentence at least 2 | auto | error |
| I2 | Causal words ("caused", "drove", "because") need a decomposition fact; otherwise say "is associated with" | auto | error |
| I3 | A small-sample fact, or one whose interval crosses zero, is not the main conclusion | auto | error |
| I4 | If overall and segment directions disagree, say so (Simpson check) | auto | error |
| I5 | Caveats list the data limits found in profiling | judge | warning |
| I6 | A decision memo names at least one counter-argument or alternative explanation | judge | warning |
| W1 | The first sentence is the answer, with direction and size (BLUF) | judge | error |
| W2 | Each section title is a conclusion sentence, 30 characters or fewer | auto + judge | warning |
| W3 | Reading only the titles gives the whole argument; supporting points don't overlap | judge | warning |
| A1 | One to three actions, each with a verb, an owner role and a time | auto | error |
| A2 | Actions use the same facts as the conclusion; a memo has an explicit decision request | auto + judge | error |
| N7 | Probabilities and risks are also given as natural frequencies ("3 in 10 customers", not only "30%"), and uncertainty is shown as a range, not a single point | judge | warning |
| W4 | A decision memo shows each option's outcome in three cases: likely, ambitious and worst. The context section states the gap from where things are now to what is possible | judge | warning |

## Credits

Some rules (same scale for same units, unified notation, titles that carry the message) adapt ideas from the International Business Communication Standards (IBCS®), © IBCS Association, published under CC BY-SA 4.0. Writing structure follows the pyramid principle (BLUF, SCQA). N7 restates research on communicating risk with natural frequencies (for example Franconeri et al., "The Science of Visual Data Communication", 2021). W4 restates ideas from Nancy Duarte (the gap between "what is" and "what could be", *Resonate*) and 劉奕酉. These are paraphrased ideas, not quotations; see `CREDITS.md`. This file is licensed CC BY-SA 4.0.
