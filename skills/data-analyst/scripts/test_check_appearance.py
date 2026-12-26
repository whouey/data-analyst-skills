"""檢查器的回歸測試：範本必須全過；已知的裸 agent 輸出必須抓到特定問題。
用法：python3 test_check_appearance.py"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent          # templates-skills/
CHK = [sys.executable, str(HERE / "check_appearance.py")]


def run(path, *extra):
    out = subprocess.run(CHK + [str(path), "--json", *extra], capture_output=True, text=True).stdout
    return {r["id"]: r for r in json.loads(out)[str(path)]}


ok = True
for t in sorted((HERE.parent / "templates").glob("*.html")):
    fails = [k for k, r in run(t).items() if r["status"] == "fail"]
    print(("ok  " if not fails else "BAD ") + t.name, fails)
    ok &= not fails

bare = ROOT / "examples/appearance-before-after/runs/op-bare-1/output.html"
if bare.exists():
    r = run(bare, "--doc", "one-pager", "--reader", "manager")
    expect = {"L1": "fail", "P3": "fail", "Z4": "fail", "H1": "fail", "M4": "pass", "Z3": "pass"}
    bad = {k: r[k]["status"] for k, v in expect.items() if r[k]["status"] != v}
    print(("ok  " if not bad else "BAD ") + "op-bare-1 known findings", bad)
    ok &= not bad

# 已知誤判的回歸測試（2026-12-20 修正）
import tempfile
tpl = (HERE.parent / "templates" / "one-pager.html").read_text(encoding="utf-8")
cases = {
    "F4 負的水準值不是增減": ('<div class="kpi-value">3.94<span class="kpi-unit">億元</span></div>',
                         '<div class="kpi-value">−9.3<span class="kpi-unit">分</span></div>', "F4"),
    "F1 「69 元」後接「B 物流」": ("<li>9 月含中秋檔期", "<li>每件 69 元</li><li>B 物流準時率下降。9 月含中秋檔期", "F1"),
    "F2 「80% 以上」": ("<li>9 月含中秋檔期", "<li>回覆率維持 80% 以上。</li><li>9 月含中秋檔期", "F2"),
}
for name, (old, new, cid) in cases.items():
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(tpl.replace(old, new, 1))
    st = run(Path(f.name))[cid]["status"]
    print(("ok  " if st == "pass" else "BAD ") + name, st)
    ok &= st == "pass"

# 依好壞上色（P4）
p4 = {
    "成本年減標綠應通過": ('<div class="kpi" data-polarity="higher-better">\n    <div class="kpi-label">平均客單價</div>',
                       '<div class="kpi" data-polarity="lower-better">\n    <div class="kpi-label">平均成本</div>', "pass",
                       ('<div class="kpi-delta good">▲ 1.4%', '<div class="kpi-delta good">▼ 1.4%')),
    "營收下降卻標綠應不通過": ('<div class="kpi-delta good">▲ 12.4%', '<div class="kpi-delta good">▼ 12.4%', "fail", None),
    "沒宣告極性應不通過": ('<div class="kpi" data-polarity="higher-better">\n    <div class="kpi-label">訂單數</div>',
                        '<div class="kpi">\n    <div class="kpi-label">訂單數</div>', "fail", None),
    "非行情圖用 s-up 應不通過": ('class="s-good" x="120" y="34"', 'class="s-up" x="120" y="34"', "fail", None),
}
for name, (old, new, want, extra) in p4.items():
    h = tpl.replace(old, new, 1)
    assert h != tpl, name
    if extra:
        h = h.replace(extra[0], extra[1], 1)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(h)
    st = run(Path(f.name))["P4"]["status"]
    print(("ok  " if st == want else "BAD ") + name, st)
    ok &= st == want

# 讀者職稱（M6）
m6 = {
    "人資長用 exec 應不通過": [('content="電商事業部主管"', 'content="人資長"'), ('data-reader="manager"', 'data-reader="exec"')],
    "執行長用 manager 應不通過": [('content="電商事業部主管"', 'content="執行長"')],
    "執行長用 exec 應通過": [('content="電商事業部主管"', 'content="執行長"'), ('data-reader="manager"', 'data-reader="exec"')],
}
for name, subs in m6.items():
    h = tpl
    for a, b in subs:
        h = h.replace(a, b, 1)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(h)
    st = run(Path(f.name))["M6"]["status"]
    want = "pass" if name.endswith("應通過") else "fail"
    print(("ok  " if st == want else "BAD ") + name, st)
    ok &= st == want
sys.exit(0 if ok else 1)
