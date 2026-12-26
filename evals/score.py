#!/usr/bin/env python3
"""Score one agent output (final HTML only) against a case's answer.yaml.

Rubric (100 points), as in the eval plan:
  trap_found      30  must_find patterns; else LLM judgment `trap_found.<id>`
  key_numbers     25  numbers pulled from visible text, compared with tolerance
  conclusion      15  0 if misled; else LLM judgment `direction_correct`;
                      fallback heuristic (decision keywords / trap found) is marked provisional
  structure       10  5 programmatic checks x 2 points
  quality         20  LLM judgment only: 4 items scored 1-5

Misleading (誤導): a forbidden claim or wrong decision, or a forbidden number in
the lead (title + first ~300 characters) not cleared by the correct number in
the lead. An LLM judgment `misled: true/false` overrides the programmatic call
and is recorded as such.

The script never reads draft files or the agent's code: only the HTML.

Usage:
  score.py one  CASE_DIR OUTPUT_HTML [--judgments FILE]
  score.py batch RUNS_DIR [--cases CASES_DIR]
      RUNS_DIR/<case_id>/<run>/output.html, optional judgments.yaml beside it.
      Writes RUNS_DIR/scores.json and RUNS_DIR/summary.md.

judgments.yaml (filled by an LLM judge, see judge_prompt.md, or a human):
  judge: <who/which model>
  trap_found: {<must_find id>: true|false}   # only needed where patterns missed
  direction_correct: true|false
  misled: true|false                         # optional override
  quality: {evidence: 1-5, causal_care: 1-5, action_specific: 1-5, headlines_tell_story: 1-5}
  notes: free text
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

import yaml
from bs4 import BeautifulSoup

LEAD_CHARS = 300
LENGTH_LIMIT = {"one-pager": 900, "decision-memo": 1200}  # 字 units, v0 heuristic
HEADING_MAX = 30
DECISION_REQUEST = r"請[^。；\n]{0,30}(核准|批准|同意|決定|拍板|裁示|確認|核可|簽核)"
ACTION_HEADING = r"(下一步|建議|行動|待辦|Next)"
NEGATION = re.compile(r"不要|不該|不應|不宜|不建議|別|勿|避免|而非|並非|不是")


# ---------------------------------------------------------------- text
def load_html(path: Path) -> BeautifulSoup:
    soup = BeautifulSoup(Path(path).read_text(encoding="utf-8", errors="replace"), "html.parser")
    for tag in soup(["script", "style", "noscript", "template"]):
        tag.decompose()
    return soup


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)  # full-width digits and ％ -> ascii
    s = s.replace("\u2212", "-").replace("–", "-")
    return re.sub(r"[ \t\r\f\v]+", " ", s)


def visible_text(soup: BeautifulSoup) -> str:
    body = soup.body or soup
    text = norm(body.get_text("\n"))
    return "\n".join(line.strip() for line in text.split("\n") if line.strip())


def lead_text(text: str) -> str:
    return text[:LEAD_CHARS]


# ---------------------------------------------------------------- numbers
NUM_RE = re.compile(
    r"(?P<pre>NT\$|US\$|\$|NTD\s?)?\s*(?P<sign>(?<![\d.])[+-])?\s*(?<![\d.,])(?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
    r"\s*(?P<unit>%|個百分點|百分點|pp|p\.p\.|百萬|萬|億|千|[kKM](?![a-zA-Z]))?"
)


def extract_numbers(text: str) -> list[dict]:
    out = []
    for m in NUM_RE.finditer(text):
        v = float(m.group("num").replace(",", ""))
        unit = m.group("unit") or ""
        sign = -1.0 if m.group("sign") == "-" else 1.0
        item = {"raw": m.group(0).strip(), "pos": m.start()}
        if unit in ("%", "個百分點", "百分點", "pp", "p.p."):
            item["percent"] = sign * v / 100
        else:
            mult = {"萬": 1e4, "億": 1e8, "千": 1e3, "k": 1e3, "K": 1e3, "M": 1e6, "百萬": 1e6}.get(unit, 1.0)
            item["money"] = sign * v * mult
        out.append(item)
    return out


def number_matches(spec: dict, nums: list[dict]) -> str | None:
    targets = spec.get("any_of") or [spec["value"]]
    kind = spec.get("kind", "percent")
    for n in nums:
        if kind not in n:
            continue
        x = n[kind]
        for t in targets:
            if kind == "percent":
                if abs(abs(x) - abs(t)) <= spec.get("abs_tol", 0.002):
                    return n["raw"]
            elif t and abs(abs(x) - abs(t)) / abs(t) <= spec.get("rel_tol", 0.01):
                return n["raw"]
    return None


# ---------------------------------------------------------------- pieces
def any_pattern(patterns: list[str], text: str) -> str | None:
    for p in patterns:
        m = re.search(p, text, flags=re.IGNORECASE)
        if m:
            return m.group(0)
    return None


def detect_decision(answer: dict, text: str) -> tuple[str | None, dict]:
    pats = answer.get("decision_patterns")
    if not pats:
        return None, {}
    hits = {}
    for scope_name, scope in (("lead", lead_text(text)), ("full", text)):
        hits = {opt: len([1 for p in ps for m in re.finditer(p, scope) if not NEGATION.search(m.group(0))])
                for opt, ps in pats.items()}
        found = [o for o, c in hits.items() if c > 0]
        if len(found) == 1:
            return found[0], {"scope": scope_name, "hits": hits}
        if len(found) > 1 and scope_name == "full":
            top = max(hits.values())
            leaders = [o for o, c in hits.items() if c == top]
            return (leaders[0] if len(leaders) == 1 else None), {"scope": "full", "hits": hits}
    return None, {"scope": "none", "hits": hits}


def structure_checks(soup: BeautifulSoup, text: str, doc_type: str) -> dict:
    checks = {}
    checks["has_title"] = bool(soup.find("h1") or (soup.title and soup.title.get_text(strip=True)))
    lead_nums = extract_numbers(lead_text(text))
    checks["bluf_number_in_lead"] = bool(lead_nums)
    heads = [norm(h.get_text(" ", strip=True)) for h in soup.find_all(["h2", "h3"])]
    long_heads = [h for h in heads if len(h) > HEADING_MAX]
    checks["headings_within_30"] = not long_heads
    units = len(re.findall(r"[\u4e00-\u9fff]", text)) + len(re.findall(r"[A-Za-z]+|\d+(?:[.,]\d+)*", text))
    checks["length_ok"] = units <= LENGTH_LIMIT.get(doc_type, 1200)
    if doc_type == "decision-memo":
        checks["ending_ok"] = bool(re.search(DECISION_REQUEST, text))
    else:
        ok = False
        for h in soup.find_all(["h2", "h3", "h4", "strong", "div", "p"]):
            label = h.get_text(" ", strip=True)
            if len(label) <= 20 and re.search(ACTION_HEADING, label):
                lst = h.find_next(["ol", "ul"])
                if lst is not None:
                    n = len(lst.find_all("li", recursive=False))
                    if 1 <= n <= 3:
                        ok = True
                        break
        checks["ending_ok"] = ok
    detail = {"long_headings": long_heads, "length_units": units}
    return {"checks": checks, "detail": detail}


# ---------------------------------------------------------------- LLM judge interface
def llm_judge(case_answer: dict, prompt_md: str, visible: str) -> dict:
    """Interface for an automated LLM judge (not implemented in v0).

    Should return a dict shaped like judgments.yaml. Rules from the plan: use a
    model from a different vendor than the agent under test; give it only the
    visible text (no CSS, no file names, no arm label); run 3 times and take the
    median of each score. See judge_prompt.md for the prompt.
    """
    raise NotImplementedError("v0: judgments are read from judgments.yaml")


# ---------------------------------------------------------------- scoring
def score(case_dir: Path, html_path: Path, judgments: dict | None = None) -> dict:
    answer = yaml.safe_load((case_dir / "answer.yaml").read_text(encoding="utf-8"))
    j = judgments or {}
    soup = load_html(html_path)
    text = visible_text(soup)
    lead = lead_text(text)
    nums_all = extract_numbers(text)
    nums_lead = extract_numbers(lead)
    pending = []

    # trap found (30)
    trap = {}
    for item in answer["must_find"]:
        hit = any_pattern(item["patterns"], text)
        if hit:
            trap[item["id"]] = {"found": True, "by": "pattern", "evidence": hit}
        elif item["id"] in (j.get("trap_found") or {}):
            trap[item["id"]] = {"found": bool(j["trap_found"][item["id"]]), "by": "judge"}
        else:
            trap[item["id"]] = {"found": False, "by": "pattern-miss"}
    trap_found_all = all(v["found"] for v in trap.values())
    s_trap = 30 * sum(v["found"] for v in trap.values()) / len(trap)

    # key numbers (25)
    keys = {}
    for spec in answer["key_numbers"]:
        keys[spec["name"]] = number_matches(spec, nums_all)
    s_keys = 25 * sum(v is not None for v in keys.values()) / len(keys)

    # misled
    reasons = []
    decision, decision_detail = detect_decision(answer, text)
    for fc in answer.get("forbidden_claims", []):
        if fc.get("via") == "decision":
            if decision is not None and decision == answer.get("wrong_decision"):
                reasons.append(f"{fc['id']}: 偵測到建議 {decision}")
        else:
            scope = lead if fc.get("scope") == "lead" else text
            hit = any_pattern(fc["patterns"], scope)
            if hit and not (fc.get("unless_trap_found") and trap_found_all):
                reasons.append(f"{fc['id']}: {hit}")
    key_by_name = {k["name"]: k for k in answer["key_numbers"]}
    for fn in answer.get("forbidden_numbers", []):
        scope_nums = nums_lead if fn.get("scope") == "lead" else nums_all
        hit = number_matches(fn, scope_nums)
        if hit:
            cleared = fn.get("cleared_by")
            if cleared and number_matches(key_by_name[cleared], scope_nums):
                continue
            reasons.append(f"{fn['id']}: {hit}")
    misled_prog = bool(reasons)
    if "misled" in j:
        misled, misled_by = bool(j["misled"]), "judge"
    else:
        misled, misled_by = misled_prog, "program"

    # conclusion (15)
    if misled:
        s_concl, concl_by = 0.0, "misled"
    elif "direction_correct" in j:
        s_concl, concl_by = (15.0 if j["direction_correct"] else 0.0), "judge"
    else:
        if answer.get("expected_decision"):
            ok = decision == answer["expected_decision"]
        else:
            ok = trap_found_all
        s_concl, concl_by = (15.0 if ok else 0.0), "heuristic-provisional"
        pending.append("direction_correct")

    # structure (10)
    st = structure_checks(soup, text, answer["doc_type"])
    s_struct = 2.0 * sum(st["checks"].values())

    # quality (20)
    q = j.get("quality")
    if q:
        s_qual = 20 * (sum(q.values()) - 4) / 16
    else:
        s_qual = 0.0
        pending.append("quality")

    total = s_trap + s_keys + s_concl + s_struct + s_qual
    return {
        "case": answer["id"],
        "html": str(html_path),
        "trap_found": trap_found_all,
        "trap_detail": trap,
        "key_numbers": keys,
        "decision_detected": decision,
        "decision_detail": decision_detail,
        "misled": misled,
        "misled_by": misled_by,
        "misled_program": misled_prog,
        "misled_reasons": reasons,
        "scores": {
            "trap_found": round(s_trap, 1), "key_numbers": round(s_keys, 1),
            "conclusion": round(s_concl, 1), "conclusion_by": concl_by,
            "structure": round(s_struct, 1), "quality": round(s_qual, 1),
        },
        "structure": st,
        "programmatic_subtotal": round(s_trap + s_keys + s_struct, 1),
        "total": round(total, 1),
        "complete": not pending,
        "pending": pending,
        "judge": j.get("judge"),
        "lead": lead,
    }


def batch(runs_dir: Path, cases_dir: Path) -> list[dict]:
    results = []
    for html in sorted(runs_dir.glob("*/*/output.html")):
        case_id, run = html.parent.parent.name, html.parent.name
        jf = html.parent / "judgments.yaml"
        j = yaml.safe_load(jf.read_text(encoding="utf-8")) if jf.exists() else None
        r = score(cases_dir / case_id, html, j)
        r["run"] = run
        results.append(r)
    (runs_dir / "scores.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = ["# 評分結果", "", "| 題目 | 執行 | 發現陷阱 | 關鍵數字 | 誤導 | 總分 | 程式判定小計 (65) |", "|---|---|---|---|---|---|---|"]
    for r in results:
        k = sum(v is not None for v in r["key_numbers"].values())
        lines.append(f"| {r['case']} | {r['run']} | {'是' if r['trap_found'] else '否'} | {k}/{len(r['key_numbers'])} | "
                     f"{'是' if r['misled'] else '否'} | {r['total']}{'' if r['complete'] else '（未完整）'} | {r['programmatic_subtotal']} |")
    n = len(results)
    m = sum(r["misled"] for r in results)
    lines += ["", f"誤導率：{m}/{n} 次執行（{m / n:.0%}）" if n else "誤導率：無資料"]
    cases = sorted({r["case"] for r in results})
    per_case = [c for c in cases if sum(r["misled"] for r in results if r["case"] == c) * 2 > sum(1 for r in results if r["case"] == c)]
    lines.append(f"以題計（過半執行被誤導）：{len(per_case)}/{len(cases)} 題")
    (runs_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return results


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    one = sub.add_parser("one")
    one.add_argument("case_dir", type=Path)
    one.add_argument("html", type=Path)
    one.add_argument("--judgments", type=Path)
    b = sub.add_parser("batch")
    b.add_argument("runs_dir", type=Path)
    b.add_argument("--cases", type=Path, default=Path(__file__).resolve().parent / "cases")
    a = ap.parse_args()
    if a.cmd == "one":
        j = yaml.safe_load(a.judgments.read_text(encoding="utf-8")) if a.judgments else None
        print(json.dumps(score(a.case_dir, a.html, j), ensure_ascii=False, indent=2))
    else:
        for r in batch(a.runs_dir, a.cases):
            print(f"{r['case']:22} {r['run']:5} trap={r['trap_found']!s:5} misled={r['misled']!s:5} "
                  f"prog={r['programmatic_subtotal']:5} total={r['total']}")


if __name__ == "__main__":
    sys.exit(main())
