# data-analyst-skills

An agent skill that turns a data file into a **one-page summary** or a **decision memo**: a single HTML file where every number comes from computed facts, common data traps are checked before writing, and the look is the same every time you run it. Two optional features, added when you ask for them: **Traditional Chinese and English in one report** with a switch button, and a **dark theme** that follows the system. The examples and the showcase use both.

**Live showcase:** [whouey.github.io/data-analyst-skills](https://whouey.github.io/data-analyst-skills/). It shows reports made with and without the skill, side by side, in Chinese and English, light and dark.

[繁體中文說明](README.zh-TW.md) · [Before/after showcase](https://whouey.github.io/data-analyst-skills/) · [Appearance spec](skills/data-analyst/reference/appearance.md) · [Evals](evals/)

## Why

Ask an AI agent for "a summary of this sales file" twice and you get two documents that look different: different colours, a different number of KPI cards, nine font sizes, a topic as the title instead of a conclusion. A manager who reads these every month has to relearn each one.

This pack gives the agent a fixed document structure, a design spec with a template, a Traditional Chinese (Taiwan) locale preset, and a checker that reports rule by rule what is wrong. The agent fixes the failures before it hands the file over.

By default the agent works with you step by step. It stops at five checkpoints and gives you 2–3 options at each: who reads it and what they decide, which of three candidate conclusions to lead with, which KPIs and chart types to use (and whether to add the optional features), what to change in the draft, and whether to save your choices to `preferences.yaml` so next time it asks only about what changed. It checks the data and writes the report itself in between. Say "just do it" and it does everything in one go, then lists what it chose for you.

## What's in it

| Path | What |
|---|---|
| `skills/data-analyst/SKILL.md` | The skill: five checkpoints with the user (or a quick mode) around an 8-step workflow from brief to checked HTML |
| `skills/data-analyst/reference/appearance.md` | Appearance spec v0: layout, type scale, colour, number formats, charts, reader modes. Each rule has an ID the checker reports |
| `skills/data-analyst/reference/presets/zh-TW.*`, `en-US.*` | Language presets for the two halves of each report: Taiwan wording, punctuation and 萬/億 units; English K/M/B units and dates |
| `skills/data-analyst/reference/analysis-rules.md` | Data checks, fact types, chart choice and 22 content rules |
| `skills/data-analyst/templates/` | One-pager and decision-memo templates with design tokens; `bilingual-dark/` shows both options, `options/` holds their CSS and switch buttons; `preferences.yaml` shows the fields of the preferences file |
| `skills/data-analyst/scripts/check_appearance.py` | Checker: up to 46 checks, standard library only, deterministic; for bilingual or dark reports it runs every rule for each language and theme and checks that the languages pair up with the same numbers; `compare` mode diffs two runs |
| `evals/` | Trap datasets (Simpson's paradox, duplicate rows, partial period), answer keys and a scorer |
| `examples/` | Raw agent outputs with and without the skill, checker reports, blind-judge verdicts |
| `site/` | Static before/after showcase built from `examples/public-datasets` |

## Quick start

Copy the skill into your agent's skills folder, for example with Claude Code:

```sh
cp -r skills/data-analyst ~/.claude/skills/        # or <project>/.claude/skills/
```

Then ask for a summary or memo from a data file. To check any HTML report yourself:

```sh
python3 skills/data-analyst/scripts/check_appearance.py output.html
python3 skills/data-analyst/scripts/check_appearance.py compare run1.html run2.html
```

The pack is designed to sit next to Anthropic's official data plugin ([knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins), Apache-2.0), not to replace or fork it.

## Results so far

All runs below used the same Claude model through Claude Code subagents, each in a clean folder with the same prompt and data. "With skill" runs also had the `skills/data-analyst` folder.

**Four public datasets** (`examples/public-datasets`, 2 runs per arm, spec v0.2, with-skill runs redone 2026-12-27 after the chart rules G6–G9 and U1 were added):

| Scenario | Document | Without skill: checks passed | With skill | Checks that differ between the 2 runs (without / with) |
|---|---|---|---|---|
| Telco churn (IBM) | Decision memo | 61%, 55% | 100%, 100% | 6 / 2 |
| Online Retail II (UCI) | One-pager for a CEO | 47%, 56% | 100%, 100% | 7 / 0 |
| Bike Sharing (UCI) | Decision memo | 64%, 61% | 100%, 100% | 5 / 2 |
| Taiwan tourism (data.gov.tw) | One-pager | 56%, 56% | 100%, 100% | 4 / 1 |

For these with-skill runs the prompt also asked for the Chinese/English switch and the dark theme, so the examples show both options; without such a request the skill makes a single-language, light report. All 8 pass all 42–46 checks that apply in Chinese and English, light and dark. The percentages leave out 10 checks the task didn't ask for and an agent without the skill can't know about: 5 that test the spec's own markup, and the 5 bilingual and dark-theme checks. The remaining differences between with-skill runs are choices that both pass, such as whether to include a table.

**Five synthetic topics** (`examples/appearance-before-after`, 3 runs per arm, 30 runs, run with spec v0 before the bilingual and dark-theme rules): with the skill 15 of 15 outputs passed every check with 0 differences between runs; without it 44–58% of checks passed, with 6–11 differences. A blind judge preferred the skill's output in 12 of 15 pairs; the one topic it lost (an employee survey) led to two spec changes; after them the average scores were close (7.7 vs 7.3) but the skill won only 1 of 3 pairs.

**Data traps** (`evals/`, 3 cases × 3 runs): the agent without the skill caught all three traps every time, so these v0 cases are too easy to show a difference. Harder cases and smaller models are next.

## Limits, stated plainly

- The spec and the checker were written by the same author, so the "with skill" arm effectively had the answer key. The results show the spec can be followed reliably, not that it is the best-looking design.
- The blind judge was the same model as the one being tested, and the shared template makes skill outputs easy to recognise. No human has rated the aesthetics yet, and there are no screenshots in this repo.
- Only one model was tested. Smaller models may behave differently.
- The spec controls appearance, not analysis. Two runs with the skill can still report different numbers (Online Retail II: 3.0% vs 2.7% growth).
- The checker can tell that the two languages pair up and carry the same numbers, but not whether the English reads well or says the same thing. No one has rendered the pages in a browser for this repo, so the dark theme has been checked by its colour values and contrast ratios, not by eye.
- The content rules (N, C, I, W, A) are not machine-checked yet; the planned `profile.py`, `facts.py`, `render.py` and `lint.py` don't exist yet.
- The comparison against the official data plugin, and the plugin plus this pack, hasn't been run.

## Roadmap

1. Harder trap cases (v0 to 14, then 24) and runs on smaller models.
2. Fact scripts and a content linter, so every number in the text is traceable by code.
3. Four-arm eval: bare agent, official data plugin, this pack, both together; human calibration of the judge.
4. More language pairs (English-first reports, other locales).

## Licence

- Code, templates, evals, examples and the site: [MIT](LICENSE).
- Rule documents in `skills/data-analyst/reference/`: [CC BY-SA 4.0](LICENSE-CC-BY-SA-4.0.txt), because some rules adapt the International Business Communication Standards (IBCS®).
- Bundled datasets keep their own licences; see [NOTICE.md](NOTICE.md).

The rules draw on IBCS, the ONS Service Manual, the Royal Statistical Society and the authors listed in [CREDITS.md](CREDITS.md).

Contributions, especially new trap cases, are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).
