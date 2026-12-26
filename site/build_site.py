#!/usr/bin/env python3
"""產生展示頁（site/）。只用標準函式庫；產出是純靜態 HTML，直接放 GitHub Pages，不需要建置步驟。

用法：python3 site/build_site.py   （在 repo 根目錄或任何地方執行都可以）
讀：examples/public-datasets/<情境>/{prompt.md,runs/,reports/}、examples/public-datasets/summary.json
寫：site/index.html、site/s/<情境>.html、site/examples/<情境>/<組>-<次>.html
"""
import html, json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "examples" / "public-datasets"
OUT = Path(__file__).resolve().parent

MARK = {"M3", "M5", "M6", "L1", "G2"}  # 只看標記、讀者看不到的檢查項

META = {
    "telco-churn": {
        "title": "電信客戶流失：要不要推轉約優惠",
        "dataset": "IBM Telco Customer Churn",
        "rows": "7,043 位客戶",
        "licence": "未標示（IBM 範例資料）",
        "redist": "不附檔，附下載腳本",
        "source": "IBM/telco-customer-churn-on-icp4d（GitHub）",
        "reader_label": "行銷部副總",
        "takeaway": "不裝規範的兩份，主色一藍一紅、標題都超過 30 字、篇幅超過上限；裝了兩份都 33 項全過，兩次之間 0 項不同。",
    },
    "online-retail": {
        "title": "線上零售：給執行長的年度一頁摘要",
        "dataset": "UCI Online Retail II",
        "rows": "1,067,371 筆交易",
        "licence": "CC BY 4.0",
        "redist": "可以，但檔案大，附下載腳本",
        "source": "UCI Machine Learning Repository #502",
        "reader_label": "執行長",
        "takeaway": "給執行長看，不裝的兩份寫了 664 和 852 字、8 到 9 種字級；裝了照高階主管版本收在 350 字內、3 張 KPI。",
    },
    "bike-sharing": {
        "title": "共享單車：保養排在哪個月、哪個時段",
        "dataset": "UCI Bike Sharing",
        "rows": "2011–2012 每日與每小時",
        "licence": "CC BY 4.0",
        "redist": "可以，已附原檔",
        "source": "UCI Machine Learning Repository #275",
        "reader_label": "營運部經理",
        "takeaway": "兩組的建議都是 1 月深夜，但不裝的兩份各用 10 種字級、6 個以上彩色，第 2 份標題是題目不是結論。",
    },
    "tw-tourism": {
        "title": "台灣觀光：2024 年遊客恢復到哪裡",
        "dataset": "交通部觀光署 主要遊憩據點遊客人數",
        "rows": "2012–2024 各類型每月",
        "licence": "政府資料開放授權條款第 1 版",
        "redist": "可以，已附原檔",
        "source": "政府資料開放平臺 data.gov.tw #7327",
        "reader_label": "國內旅遊組組長",
        "takeaway": "原始檔數字格式不一、類型改過名；不裝的兩份標題 63 到 65 字、百分比沒有小數，裝了標題 30 字內、24 個增減值都依好壞上色。",
    },
}
DOC_LABEL = {"one-pager": "一頁式摘要", "decision-memo": "決策備忘錄"}
ARM_LABEL = {"bare": "不裝規範", "spec": "裝規範"}

CSS = r"""
:root {
  color-scheme: light;
  --font-sans: "Noto Sans TC", "PingFang TC", "Microsoft JhengHei", sans-serif;
  --fs-kpi: 30px; --fs-h1: 26px; --fs-h2: 18px; --fs-body: 15px; --fs-small: 13px; --fs-tiny: 12px;
  --lh-body: 1.75; --lh-tight: 1.35;
  --sp-1: 4px; --sp-2: 8px; --sp-3: 12px; --sp-4: 16px; --sp-5: 24px; --sp-6: 32px; --sp-7: 48px;
  --ink: #1A1D23; --ink-2: #4A5160; --muted: #8A93A3;
  --line: #E3E6EB; --surface: #F6F7F9; --bg: #FFFFFF;
  --series: #B8C0CC; --series-2: #D5DAE1;
  --accent: #1F4E79; --accent-soft: #E8EEF5;
  --good: #2E7D32; --bad: #C8102E; --neutral: #8A93A3;
}
* { box-sizing: border-box; }
html { background: var(--surface); }
body { margin: 0; font-family: var(--font-sans); font-size: var(--fs-body); line-height: var(--lh-body); color: var(--ink); font-variant-numeric: tabular-nums; }
a { color: var(--accent); }
.wrap { max-width: 1200px; margin: 0 auto; padding: var(--sp-6) var(--sp-5); }
.narrow { max-width: 960px; }
.page { background: var(--bg); padding: var(--sp-6); margin-bottom: var(--sp-5); }
.eyebrow { font-size: var(--fs-small); color: var(--ink-2); margin: 0 0 var(--sp-2); }
h1 { font-size: var(--fs-h1); line-height: var(--lh-tight); margin: 0 0 var(--sp-2); }
h2 { font-size: var(--fs-h2); line-height: var(--lh-tight); margin: 0 0 var(--sp-3); }
p { margin: 0 0 var(--sp-3); }
.lede { color: var(--ink-2); margin-bottom: var(--sp-5); }
.kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: var(--sp-3); margin-bottom: var(--sp-5); }
.kpi { background: var(--surface); padding: var(--sp-4); border-top: 3px solid var(--line); }
.kpi.is-key { border-top-color: var(--accent); }
.kpi-label { font-size: var(--fs-small); color: var(--ink-2); }
.kpi-value { font-size: var(--fs-kpi); font-weight: 700; line-height: var(--lh-tight); margin: var(--sp-1) 0; }
.kpi-unit { font-size: var(--fs-small); font-weight: 400; color: var(--ink-2); margin-left: var(--sp-1); }
.kpi-note { font-size: var(--fs-small); color: var(--muted); }
.good { color: var(--good); } .bad { color: var(--bad); }
figure.chart { margin: 0 0 var(--sp-5); }
figure.chart figcaption { font-weight: 700; margin-bottom: var(--sp-2); }
figure.chart figcaption .unit { display: block; font-size: var(--fs-tiny); font-weight: 400; color: var(--muted); }
figure.chart svg { width: 100%; height: auto; display: block; }
svg text { font-family: var(--font-sans); font-size: 12px; fill: var(--muted); }
svg .label { fill: var(--ink-2); } svg .label-key { fill: var(--accent); font-weight: 700; }
svg .grid { stroke: var(--line); stroke-width: 1; }
svg .s-base { fill: var(--series); } svg .s-key { fill: var(--accent); }
.cards { display: grid; grid-template-columns: repeat(2, 1fr); gap: var(--sp-4); }
.card { display: block; background: var(--bg); border-top: 3px solid var(--accent); padding: var(--sp-5); text-decoration: none; color: var(--ink); }
.card:hover { background: var(--accent-soft); }
.card h3 { font-size: var(--fs-h2); line-height: var(--lh-tight); margin: 0 0 var(--sp-2); }
.card .meta { font-size: var(--fs-small); color: var(--ink-2); margin-bottom: var(--sp-3); }
.card .score { display: flex; gap: var(--sp-5); margin-bottom: var(--sp-3); }
.card .score div { font-size: var(--fs-small); color: var(--ink-2); }
.card .score strong { display: block; font-size: var(--fs-h2); color: var(--ink); }
.card .score .spec strong { color: var(--accent); }
.card p { font-size: var(--fs-small); margin: 0; }
table { width: 100%; border-collapse: collapse; }
th { font-size: var(--fs-small); color: var(--ink-2); text-align: left; border-bottom: 2px solid var(--ink); padding: var(--sp-2); }
td { padding: var(--sp-2); border-bottom: 1px solid var(--line); vertical-align: top; }
td.num, th.num { text-align: right; }
.table-wrap { overflow-x: auto; }
.table-unit { font-size: var(--fs-tiny); color: var(--muted); margin-top: var(--sp-1); }
ul { margin: 0; padding-left: var(--sp-5); } li { margin-bottom: var(--sp-2); }
footer.notes { font-size: var(--fs-tiny); color: var(--muted); border-top: 1px solid var(--line); padding-top: var(--sp-3); }
footer.notes p { margin: 0 0 var(--sp-1); }
/* 情境頁 */
.facts { display: grid; grid-template-columns: repeat(4, 1fr); gap: var(--sp-3); font-size: var(--fs-small); margin-bottom: var(--sp-4); }
.facts div { background: var(--surface); padding: var(--sp-3); }
.facts span { display: block; color: var(--muted); }
details.prompt { background: var(--surface); padding: var(--sp-3) var(--sp-4); margin-bottom: var(--sp-4); font-size: var(--fs-small); }
details.prompt summary { cursor: pointer; font-weight: 700; }
details.prompt pre { white-space: pre-wrap; font-family: var(--font-sans); margin: var(--sp-2) 0 0; }
.controls { display: flex; flex-wrap: wrap; gap: var(--sp-4); align-items: center; margin-bottom: var(--sp-4); position: sticky; top: 0; background: var(--surface); padding: var(--sp-3) 0; z-index: 2; }
.seg { display: inline-flex; border: 1px solid var(--accent); }
.seg button { font: inherit; font-size: var(--fs-small); border: 0; background: var(--bg); color: var(--accent); padding: var(--sp-1) var(--sp-4); cursor: pointer; }
.seg button + button { border-left: 1px solid var(--accent); }
.seg button[aria-pressed="true"] { background: var(--accent); color: var(--bg); font-weight: 700; }
.panes { display: grid; grid-template-columns: 1fr; gap: var(--sp-4); }
.panes.side { grid-template-columns: 1fr 1fr; }
.pane { background: var(--bg); }
.pane-head { padding: var(--sp-3) var(--sp-4); border-bottom: 1px solid var(--line); }
.pane-head .arm { font-weight: 700; }
.pane-head .arm.spec { color: var(--accent); }
.pane-head .score-line { font-size: var(--fs-small); color: var(--ink-2); }
.pane-head .fails { font-size: var(--fs-tiny); color: var(--muted); margin-top: var(--sp-1); }
.frame-box { overflow: hidden; position: relative; }
.frame-box iframe { border: 0; width: 1040px; transform-origin: 0 0; display: block; }
.open-link { font-size: var(--fs-tiny); }
@media (max-width: 760px) {
  .wrap { padding: var(--sp-4); }
  .page { padding: var(--sp-4); }
  .kpis, .facts { grid-template-columns: 1fr 1fr; }
  .cards { grid-template-columns: 1fr; }
  .panes.side { grid-template-columns: 1fr; }
}
"""

JS = r"""
(function () {
  var data = JSON.parse(document.getElementById('scenario-data').textContent);
  var state = { arm: 'spec', run: 1, mode: 'toggle' };
  var panes = document.getElementById('panes');

  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  function paneHTML(arm, run) {
    var r = data.arms[arm].runs[run - 1];
    var fails = r.fails.length ? '未過：' + r.fails.map(function (f) { return esc(f.id + ' ' + f.name); }).join('、') : '全部通過';
    var src = '../examples/' + data.id + '/' + arm + '-' + run + '.html';
    return '<div class="pane"><div class="pane-head">' +
      '<div><span class="arm ' + arm + '">' + (arm === 'spec' ? '裝規範' : '不裝規範') + '・第 ' + run + ' 次</span> ' +
      '<a class="open-link" href="' + src + '" target="_blank" rel="noopener">另開完整頁面</a></div>' +
      '<div class="score-line">檢查器通過 ' + r.pass + ' / ' + r.applicable + ' 項；扣掉只看標記的 5 項後 ' + r.visible_pass + ' / ' + r.visible_applicable + '</div>' +
      '<div class="fails">' + fails + '</div></div>' +
      '<div class="frame-box"><iframe sandbox="allow-same-origin" loading="lazy" title="' + esc(data.title) + '" src="' + src + '"></iframe></div></div>';
  }

  function fit() {
    Array.prototype.forEach.call(panes.querySelectorAll('.frame-box'), function (box) {
      var f = box.querySelector('iframe');
      var scale = Math.min(1, box.clientWidth / 1040);
      f.style.transform = 'scale(' + scale + ')';
      var h = 1200;
      try { h = f.contentDocument.documentElement.scrollHeight; } catch (e) {}
      f.style.height = h + 'px';
      box.style.height = Math.ceil(h * scale) + 'px';
    });
  }

  function render() {
    if (state.mode === 'side') {
      panes.className = 'panes side';
      panes.innerHTML = paneHTML('bare', state.run) + paneHTML('spec', state.run);
    } else {
      panes.className = 'panes';
      panes.innerHTML = paneHTML(state.arm, state.run);
    }
    Array.prototype.forEach.call(panes.querySelectorAll('iframe'), function (f) { f.addEventListener('load', fit); });
    document.getElementById('arm-seg').style.display = state.mode === 'side' ? 'none' : '';
    Array.prototype.forEach.call(document.querySelectorAll('[data-set]'), function (b) {
      var k = b.getAttribute('data-set'), v = b.getAttribute('data-val');
      b.setAttribute('aria-pressed', String(state[k]) === v ? 'true' : 'false');
    });
    fit();
  }

  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-set]');
    if (!b) return;
    var k = b.getAttribute('data-set'), v = b.getAttribute('data-val');
    state[k] = k === 'run' ? Number(v) : v;
    render();
  });
  window.addEventListener('resize', fit);
  render();
})();
"""


def e(s):
    return html.escape(str(s), quote=True)


def pct(p, a):
    return f"{p / a * 100:.1f}%"


def load():
    summ = json.loads((SRC / "summary.json").read_text(encoding="utf-8"))
    for s in summ:
        for arm in ("bare", "spec"):
            for i, r in enumerate(s["arms"][arm]["runs"], 1):
                v = list(json.loads((SRC / s["id"] / "reports" / f"check-{arm}-{i}.json").read_text(encoding="utf-8")).values())[0]
                r["fails"] = [{"id": c["id"], "name": c["name"]} for c in v if c["status"] == "fail"]
        s["prompt"] = (SRC / s["id"] / "prompt.md").read_text(encoding="utf-8").strip()
        s.update(META[s["id"]])
    return summ


def head(title, depth, search=""):
    pre = "../" * depth
    search = f'<meta name="description" content="{e(search)}">\n' if search else ""
    return f"""<!DOCTYPE html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
{search}<link rel="stylesheet" href="{pre}assets/site.css">
</head>
<body>
"""


def bar_chart(summ):
    # 每個情境兩組，取兩次平均通過率
    W, rowh, left, right = 720, 56, 210, 60
    H = 24 + rowh * len(summ) + 24
    plot = W - left - right
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="各情境通過率">']
    for t in (0, 25, 50, 75, 100):
        x = left + plot * t / 100
        out.append(f'<line class="grid" x1="{x}" y1="16" x2="{x}" y2="{H - 20}"/>')
        out.append(f'<text x="{x}" y="{H - 4}" text-anchor="middle">{t}%</text>')
    for k, s in enumerate(summ):
        y0 = 24 + rowh * k
        out.append(f'<text class="label" x="{left - 12}" y="{y0 + 24}" text-anchor="end">{e(s["title"].split("：")[0])}</text>')
        for j, arm in enumerate(("bare", "spec")):
            rs = s["arms"][arm]["runs"]
            v = sum(r["pass"] / r["applicable"] for r in rs) / len(rs) * 100
            y = y0 + 6 + j * 22
            cls = "s-key" if arm == "spec" else "s-base"
            out.append(f'<rect class="{cls}" x="{left}" y="{y}" width="{plot * v / 100:.1f}" height="16"/>')
            lab = "label-key" if arm == "spec" else "label"
            out.append(f'<text class="{lab}" x="{left + plot * v / 100 + 6:.1f}" y="{y + 13}">{v:.1f}%</text>')
    out.append("</svg>")
    return "".join(out)


def build_index(summ):
    bare_rates = [r["pass"] / r["applicable"] for s in summ for r in s["arms"]["bare"]["runs"]]
    spec_rates = [r["pass"] / r["applicable"] for s in summ for r in s["arms"]["spec"]["runs"]]
    bare_diff = [s["arms"]["bare"]["differ"] for s in summ]
    spec_diff = [s["arms"]["spec"]["differ"] for s in summ]
    n_spec = len(spec_rates)
    n_spec_full = sum(1 for x in spec_rates if x == 1)
    p = [head("資料分析師技能包：前後對照展示", 0, "資料分析師技能包的前後對照展示頁：四個公開資料集，比較 AI agent 不裝與裝了報表外觀規範時寫出的一頁式摘要和決策備忘錄。每個情境可切換或並排兩組報表，看檢查器分數與未過的規則。藍灰色、繁體中文的報表風格，類似產品的成果展示頁或 benchmark 頁。")]
    p.append('<div class="wrap">')
    p.append('<div class="page">')
    p.append('<p class="eyebrow">資料分析師技能包・報表外觀規範 v0・繁體中文（台灣）預設</p>')
    p.append(f'<h1>同一題重跑兩次，裝了規範的報表 0 項不一致</h1>')
    p.append(f'<p class="lede">我們用 {len(summ)} 個公開資料集各出一題，讓同一個 agent 在不裝和裝了規範的情況下各寫兩次，再用同一支檢查器逐條比對。不裝的報表每次長得不一樣，裝了以後 {n_spec} 份全部通過，兩次之間沒有任何一項不同。</p>')
    p.append('<section class="kpis">')
    p.append(f'<div class="kpi"><div class="kpi-label">不裝規範的通過率</div><div class="kpi-value">{min(bare_rates) * 100:.1f}–{max(bare_rates) * 100:.1f}<span class="kpi-unit">%</span></div><div class="kpi-note">{len(bare_rates)} 份輸出</div></div>')
    p.append(f'<div class="kpi is-key"><div class="kpi-label">裝規範的通過率</div><div class="kpi-value">100.0<span class="kpi-unit">%</span></div><div class="kpi-note">{n_spec_full} / {n_spec} 份全過</div></div>')
    p.append(f'<div class="kpi"><div class="kpi-label">兩次不一致的檢查項</div><div class="kpi-value">{min(bare_diff)}–{max(bare_diff)}<span class="kpi-unit">→ {max(spec_diff)} 項</span></div><div class="kpi-note">不裝 → 裝規範</div></div>')
    p.append(f'<div class="kpi"><div class="kpi-label">公開資料集</div><div class="kpi-value">{len(summ)}<span class="kpi-unit">個</span></div><div class="kpi-note">含 1 個台灣政府資料</div></div>')
    p.append('</section>')
    p.append('<figure class="chart"><figcaption>四個情境都一樣：不裝規範最多過一半，裝了全過<span class="unit">單位：檢查項通過率（兩次平均）；灰色為不裝規範，藍色為裝規範</span></figcaption>')
    p.append(bar_chart(summ))
    p.append('</figure>')
    p.append('</div>')

    p.append('<h2>四個情境，點進去看前後對照</h2>')
    p.append('<div class="cards">')
    for s in summ:
        b = s["arms"]["bare"]; sp = s["arms"]["spec"]
        bs = "、".join(f'{r["pass"]}/{r["applicable"]}' for r in b["runs"])
        ss = "、".join(f'{r["pass"]}/{r["applicable"]}' for r in sp["runs"])
        p.append(f'<a class="card" href="s/{s["id"]}.html"><h3>{e(s["title"])}</h3>'
                 f'<div class="meta">{e(s["dataset"])}・{DOC_LABEL[s["doc"]]}・給{e(s["reader_label"])}</div>'
                 f'<div class="score"><div>不裝規範<strong>{bs}</strong>不一致 {b["differ"]} 項</div>'
                 f'<div class="spec">裝規範<strong>{ss}</strong>不一致 {sp["differ"]} 項</div></div>'
                 f'<p>{e(s["takeaway"])}</p></a>')
    p.append('</div>')

    p.append('<div class="page" style="margin-top: 24px">')
    p.append('<h2>資料授權：三份可以直接附在 repo，IBM 的只附下載腳本</h2>')
    p.append('<div class="table-wrap"><table><thead><tr><th>情境</th><th>資料集</th><th>授權</th><th>可再散布</th><th>來源</th></tr></thead><tbody>')
    for s in summ:
        p.append(f'<tr><td>{e(s["title"].split("：")[0])}</td><td>{e(s["dataset"])}</td><td>{e(s["licence"])}</td><td>{e(s["redist"])}</td><td>{e(s["source"])}</td></tr>')
    p.append('</tbody></table></div>')
    p.append('<p class="table-unit">授權於 2026 年 12 月 19 日在各資料來源頁確認；每個資料夾的 SOURCE.md 有完整出處與姓名標示。</p>')
    p.append('</div>')

    p.append('<div class="page">')
    p.append('<h2>怎麼測的，還有沒證明的事</h2><ul>')
    p.append('<li>受測者是 Claude 子代理，每份輸出各自一個乾淨的工作資料夾，題目和資料完全相同；「裝規範」那組多給了技能資料夾（規範、zh-TW 預設、範本、檢查器）並要求交付前自我檢查。每組各跑 2 次。</li>')
    p.append('<li>檢查器不用 LLM、不開瀏覽器，同一份檔案永遠得到同一個結果。不裝的那組不知道規範要的標記（例如 data-role、讀者職稱），所以每個情境頁也列出扣掉這 5 項只看標記的檢查後的分數。</li>')
    p.append('<li>規範和檢查器是同一個作者寫的，裝規範的那組等於拿到考卷；這裡證明的是「規範能被穩定照做」，不是「這套外觀一定比較好看」。美感需要人來評。</li>')
    p.append('<li>規範管外觀，不管分析：同一題的結論兩組大致相同，但數字仍可能因資料清理方式不同而有出入，例如零售情境裝規範的兩份淨銷售分別是 901 萬和 897 萬英鎊。</li>')
    p.append('<li>只測了一個模型；較小的模型、其他 agent 和人工評審還沒有做。</li>')
    p.append('</ul></div>')

    p.append('<footer class="notes">')
    p.append('<p>Online Retail II、Bike Sharing：UCI Machine Learning Repository，CC BY 4.0。Bike Sharing 引用 Fanaee-T, H. and Gama, J. (2013), Progress in Artificial Intelligence.</p>')
    p.append('<p>歷年國內主要遊憩據點類型遊客人數月別統計：本資料由交通部觀光署提供，取自政府資料開放平臺，依政府資料開放授權條款第 1 版使用。</p>')
    p.append('<p>Telco Customer Churn：IBM 範例資料，取自 IBM/telco-customer-churn-on-icp4d；本站只展示分析結果，不附資料檔。</p>')
    p.append('<p>程式碼 MIT；由 IBCS 改寫的規則文件 CC BY-SA 4.0。範例報表由 AI 產生，數字未經人工逐一核對。</p>')
    p.append('</footer></div></body></html>')
    (OUT / "index.html").write_text("\n".join(p), encoding="utf-8")


def build_scenario(s):
    data = {"id": s["id"], "title": s["title"], "arms": s["arms"]}
    p = [head(s["title"], 1)]
    p.append('<div class="wrap">')
    p.append('<p class="eyebrow"><a href="../index.html">← 全部情境</a></p>')
    p.append(f'<h1>{e(s["title"])}</h1>')
    p.append(f'<p class="lede">{e(s["takeaway"])}</p>')
    b = s["arms"]["bare"]; sp = s["arms"]["spec"]
    p.append('<div class="facts">')
    p.append(f'<div><span>資料集</span>{e(s["dataset"])}（{e(s["rows"])}）</div>')
    p.append(f'<div><span>授權</span>{e(s["licence"])}・{e(s["redist"])}</div>')
    p.append(f'<div><span>文件與讀者</span>{DOC_LABEL[s["doc"]]}・給{e(s["reader_label"])}</div>')
    p.append(f'<div><span>兩次不一致的檢查項</span>不裝 {b["differ"]} 項 → 裝規範 {sp["differ"]} 項（共 {b["total"]} 項）</div>')
    p.append('</div>')
    p.append(f'<details class="prompt"><summary>兩組拿到的題目（完全相同）</summary><pre>{e(s["prompt"])}</pre></details>')
    p.append('<div class="controls">')
    p.append('<div class="seg" role="group" aria-label="顯示方式"><button data-set="mode" data-val="toggle">切換</button><button data-set="mode" data-val="side">並排</button></div>')
    p.append('<div class="seg" id="arm-seg" role="group" aria-label="組別"><button data-set="arm" data-val="bare">不裝規範</button><button data-set="arm" data-val="spec">裝規範</button></div>')
    p.append('<div class="seg" role="group" aria-label="第幾次"><button data-set="run" data-val="1">第 1 次</button><button data-set="run" data-val="2">第 2 次</button></div>')
    p.append('</div>')
    p.append('<div id="panes" class="panes"></div>')
    p.append('<noscript><ul>' + "".join(
        f'<li><a href="../examples/{s["id"]}/{arm}-{i}.html">{ARM_LABEL[arm]}・第 {i} 次</a></li>'
        for arm in ("bare", "spec") for i in (1, 2)) + '</ul></noscript>')
    p.append('<script type="application/json" id="scenario-data">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + '</script>')
    p.append('<script src="../assets/compare.js"></script>')
    p.append('</div></body></html>')
    (OUT / "s" / f'{s["id"]}.html').write_text("\n".join(p), encoding="utf-8")


def main():
    summ = load()
    (OUT / "assets").mkdir(exist_ok=True)
    (OUT / "s").mkdir(exist_ok=True)
    (OUT / "assets" / "site.css").write_text(CSS.strip() + "\n", encoding="utf-8")
    (OUT / "assets" / "compare.js").write_text(JS.strip() + "\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    for s in summ:
        d = OUT / "examples" / s["id"]
        d.mkdir(parents=True, exist_ok=True)
        for arm in ("bare", "spec"):
            for i in (1, 2):
                shutil.copyfile(SRC / s["id"] / "runs" / f"{arm}-{i}" / "output.html", d / f"{arm}-{i}.html")
        build_scenario(s)
    build_index(summ)
    print("built", OUT)


if __name__ == "__main__":
    main()
