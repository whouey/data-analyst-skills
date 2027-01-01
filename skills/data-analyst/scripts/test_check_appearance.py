"""檢查器的回歸測試：範本必須全過；已知的裸 agent 輸出必須抓到特定問題。
用法：python3 test_check_appearance.py"""
import json, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent          # templates-skills/
CHK = [sys.executable, str(HERE / "check_appearance.py")]


def run(path, *extra):
    out = subprocess.run(CHK + [str(path), "--json", *extra], capture_output=True, text=True).stdout
    return {r["id"]: r for r in json.loads(out)[str(path)]}


ok = True
for t in sorted((HERE.parent / "templates").glob("*.html")) + sorted((HERE.parent / "templates" / "bilingual-dark").glob("*.html")):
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

# P4：沒有上色的增減值。文字裡也找不到增減值就是不適用，找得到就是沒上色
def strip_colour(h):
    return re.sub(r'(class="[^"]*?)\b(good|bad|neutral|up|down|flat)\b', r"\1", h)
no_class = strip_colour(tpl)
no_delta = re.sub(r"[▲▼△▽]\s*[\d.,]+\s*(%|個百分點)?|[+＋−-]\s?\d[\d,.]*\s*(%|個百分點)", "", no_class)
for name, h, want in [("增減值沒上色應不通過 P4", no_class, "fail"), ("完全沒有增減值應為不適用 P4", no_delta, "na")]:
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
        assert a in h, (name, a)
        h = h.replace(a, b, 1)
    if "exec" in h[:400]:   # exec 版：一頁式不能有明細表，先拿掉
        h = re.sub(r'<section data-role="table">.*?</section>', '', h, flags=re.S)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(h)
    st = run(Path(f.name))["M6"]["status"]
    want = "pass" if name.endswith("應通過") else "fail"
    print(("ok  " if st == want else "BAD ") + name, st)
    ok &= st == want

# 雙語（B）與深色（D）：選用功能，用 bilingual-dark 範例範本測
bi = (HERE.parent / "templates" / "bilingual-dark" / "one-pager.html").read_text(encoding="utf-8")
for name, cid in (("單一語言時 B1 不適用", "B1"), ("只有淺色時 D1 不適用", "D1")):
    st = run(HERE.parent / "templates" / "one-pager.html")[cid]["status"]
    print(("ok  " if st == "na" else "BAD ") + name, st)
    ok &= st == "na"
bd = {
    "漏翻一段應不通過 B1": ('<span lang="en">Caveats</span>', '', "B1", "fail"),
    "英文數字和中文不同應不通過 B2": ('<span lang="en">NT$186<span class="kpi-unit">M</span></span>',
                                  '<span lang="en">NT$168<span class="kpi-unit">M</span></span>', "B2", "pass_fail"),
    "沒有語言切換鈕應不通過 B3": ('data-toggle="lang"', 'data-x="lang"', "B3", "fail"),
    "深色少一個 token 應不通過 D1": (':root[data-theme="dark"] {\n  color-scheme: dark;\n  --ink: #E8EBF0;',
                                   ':root[data-theme="dark"] {\n  color-scheme: dark;', "D1", "fail"),
    "淺色灰字太淡應不通過 D2": ('--muted: #646C7B;', '--muted: #9AA2B0;', "D2", "fail"),
}
for name, (old, new, cid, want) in bd.items():
    assert old in bi, name
    h = bi.replace(old, new, 1)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(h)
    st = run(Path(f.name))[cid]["status"]
    want = "fail" if want == "pass_fail" else want
    print(("ok  " if st == want else "BAD ") + name, st)
    ok &= st == want

# 英文版也要跑既有檢查：英文 h1 改成主題句，H1 應不通過
h = bi.replace("Q3 online revenue NT$186M, up 12.4% YoY, nearly 70% from new customers</span></h1>", "Online revenue summary</span></h1>", 1)
with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
    f.write(h)
st = run(Path(f.name))["H1"]["status"]
print(("ok  " if st == "fail" else "BAD ") + "英文 h1 是主題句應不通過 H1", st)
ok &= st == "fail"

# 視覺化規則：G6–G9、U1
viz = {
    "圖少了 desc 應不通過 G7": ("<desc>年增率從", "<x-desc>年增率從", "G7", "fail"),
    "圖少了資料表應不通過 G7": ('<details class="chart-data">', '<details class="other">', "G7", "fail"),
    "有圖例應提醒 G6": ('<line class="axis" x1="120" y1="20"', '<g class="legend"><text x="0" y="0">新客</text></g><line class="axis" x1="120" y1="20"', "G6", "warn"),
    "折線 5 條應不通過 G8": ('data-chart="bar">', 'data-chart="line">' + "".join(f'<svg><polyline class="line" points="0,{i} 1,{i}"/></svg>' for i in range(5)), "G8", "fail"),
    "長條只有 2 根應提醒 G9": ('<rect class="s-base" x="70" y="119" width="56" height="61"/>\n      <rect class="s-base" x="160" y="106" width="56" height="74"/>\n', "", "G9", "warn"),
    "計畫用實心應不通過 U1": ('<rect class="s-key" x="340"', '<rect class="s-key" data-scenario="plan" x="340"', "U1", "fail"),
    "計畫用空心外框應通過 U1": ('<rect class="s-key" x="340"', '<rect class="sc-plan" data-scenario="plan" x="340"', "U1", "pass"),
    "預測用斜線應通過 U1": ('<rect class="s-key" x="340"', '<rect class="sc-forecast" data-scenario="forecast" x="340"', "U1", "pass"),
    "圖說提到預算卻沒標情境應提醒 U1": ("年增率連續 4 季上升", "年增率連續 4 季高於預算", "U1", "warn"),
}
for name, (old, new, cid, want) in viz.items():
    assert old in tpl, name
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(tpl.replace(old, new, 1))
    st = run(Path(f.name))[cid]["status"]
    print(("ok  " if st == want else "BAD ") + name, st)
    ok &= st == want

# 單一語言的英文報表：從雙語範本拿掉中文，應全過
h = re.sub(r'<(span|text|meta|title|desc)[^>]*lang="zh-Hant-TW"[^>]*?(/>|>.*?</\1>)', "", bi)
h = h.replace('lang="zh-Hant-TW" data-doc', 'lang="en-US" data-doc').replace('data-preset="zh-TW" data-langs="zh-TW en-US"', 'data-preset="en-US"')
h = re.sub(r"<title>.*?</title>", "<title>Q3 online revenue NT$186M, up 12.4% YoY, nearly 70% from new customers</title>", h)
with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
    f.write(h)
fails = [k for k, r in run(Path(f.name)).items() if r["status"] == "fail"]
print(("ok  " if not fails else "BAD ") + "只有英文的報表應全過", fails)
ok &= not fails
sys.exit(0 if ok else 1)
