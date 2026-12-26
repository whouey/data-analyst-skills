# Contributing

Thanks for helping. Issues and pull requests are welcome in English or Traditional Chinese.

## Good first contributions

- **A new trap case** for `evals/cases/`: a deterministic `generate.py` (fixed seed), `prompt.md` (the question, with no hint about the trap), `answer.yaml` (must-find points, key numbers with tolerance, forbidden claims, expected action) and `notes.md`. Copy an existing case as a starting point. Don't commit `data.csv`; it is regenerated from `generate.py`, and `answer.yaml` records its SHA-256.
- **A checker false positive or false negative**: add a failing fixture to `skills/data-analyst/scripts/test_check_appearance.py`, then the fix.
- **A new locale preset** (for example `ja-JP`): a `.md` for people and a `.json` for the checker, matching the structure of `presets/zh-TW.*` and `presets/en-US.*`.
- **Runs on other models**: follow `evals/runs/2026-12-19-bare-agent/PROTOCOL.md` and commit outputs under a new `runs/<date>-<arm>/` folder, with the model version in the protocol file.

## Before you open a pull request

```sh
python3 skills/data-analyst/scripts/test_check_appearance.py
python3 evals/tests/check_scorer.py
for c in evals/cases/*/; do python3 "$c/generate.py"; done   # data must match the hash in answer.yaml
python3 site/build_site.py                                      # if you changed examples or the checker
```

## Rules for data

- Only add data you may redistribute, and record its source and licence in a `SOURCE.md` next to it and in `NOTICE.md`.
- No personal data, and nothing from an employer or client.
- Keep files small; for large public datasets, add a download script instead.

## Licence of contributions

Code, templates and evals you contribute are licensed MIT. Changes to files in `skills/data-analyst/reference/` are licensed CC BY-SA 4.0.
