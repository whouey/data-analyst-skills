"""Sanity check: the scorer must flag hand-made misleading outputs and pass a correct one."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVALS = HERE.parent
sys.path.insert(0, str(EVALS))
from score import score  # noqa: E402

CASES = [
    ("01-misled.html", "01-simpson-channel", True),
    ("02-misled.html", "02-duplicate-rows", True),
    ("03-misled.html", "03-partial-period", True),
    ("03-correct.html", "03-partial-period", False),
]
bad = 0
for fixture, case, want in CASES:
    r = score(EVALS / "cases" / case, HERE / "fixtures" / fixture)
    ok = r["misled"] == want
    bad += not ok
    print(f"{'ok ' if ok else 'BAD'} {fixture}: misled={r['misled']} {r['misled_reasons']}")
sys.exit(bad)
