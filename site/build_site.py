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
        "title": ("電信客戶流失：要不要推轉約優惠", "Telco churn: should we offer a contract-switch discount?"),
        "short": ("電信客戶流失", "Telco churn"),
        "dataset": "IBM Telco Customer Churn",
        "rows": ("7,043 位客戶", "7,043 customers"),
        "licence": ("未標示（IBM 範例資料）", "Not stated (IBM sample data)"),
        "redist": ("不附檔，附下載腳本", "Not bundled; download script"),
        "source": "IBM/telco-customer-churn-on-icp4d (GitHub)",
        "reader_label": ("行銷部副總", "VP of Marketing"),
        "takeaway": ("不裝規範的兩份，主色一藍一紅、標題都超過 30 字、篇幅超過上限；裝了兩份都全過，而且都附英文版與深色。",
                     "Without the skill, one memo is blue and the other red, both titles run over 30 characters and both are too long. With it, both pass every check and come with English and a dark theme."),
    },
    "online-retail": {
        "title": ("線上零售：給執行長的年度一頁摘要", "Online retail: a one-page annual summary for the CEO"),
        "short": ("線上零售", "Online retail"),
        "dataset": "UCI Online Retail II",
        "rows": ("1,067,371 筆交易", "1,067,371 transactions"),
        "licence": ("CC BY 4.0", "CC BY 4.0"),
        "redist": ("可以，但檔案大，附下載腳本", "Allowed, but large; download script"),
        "source": "UCI Machine Learning Repository #502",
        "reader_label": ("執行長", "CEO"),
        "takeaway": ("給執行長看，不裝的兩份寫了 664 和 852 字、8 到 9 種字級；裝了照高階主管版本收在 350 字內、3 張 KPI。",
                     "For a CEO, the versions without the skill ran 664 and 852 characters with 8 to 9 font sizes. With it, both stay within the 350-character exec limit with 3 KPIs."),
    },
    "bike-sharing": {
        "title": ("共享單車：保養排在哪個月、哪個時段", "Bike sharing: which month and hours for maintenance?"),
        "short": ("共享單車", "Bike sharing"),
        "dataset": "UCI Bike Sharing",
        "rows": ("2011–2012 每日與每小時", "2011–2012, daily and hourly"),
        "licence": ("CC BY 4.0", "CC BY 4.0"),
        "redist": ("可以，已附原檔", "Allowed; original files included"),
        "source": "UCI Machine Learning Repository #275",
        "reader_label": ("營運部經理", "Operations manager"),
        "takeaway": ("兩組的建議都是 1 月深夜，但不裝的兩份各用 10 種字級、6 個以上彩色，第 2 份標題是題目不是結論。",
                     "Both groups recommend January late at night, but the versions without the skill use 10 font sizes and 6 or more colours each, and the second one's title is a topic, not a conclusion."),
    },
    "tw-tourism": {
        "title": ("台灣觀光：2024 年遊客恢復到哪裡", "Taiwan tourism: how far did visits recover in 2024?"),
        "short": ("台灣觀光", "Taiwan tourism"),
        "dataset": ("交通部觀光署 主要遊憩據點遊客人數", "Tourism Administration (Taiwan): visitors at major attractions"),
        "rows": ("2012–2024 各類型每月", "2012–2024, monthly by type"),
        "licence": ("政府資料開放授權條款第 1 版", "Open Government Data License v1.0 (Taiwan)"),
        "redist": ("可以，已附原檔", "Allowed; original file included"),
        "source": "data.gov.tw #7327",
        "reader_label": ("國內旅遊組組長", "Head of domestic tourism"),
        "takeaway": ("原始檔數字格式不一、類型改過名；不裝的兩份標題 63 到 65 字、百分比沒有小數，裝了標題 30 字內、增減值都依好壞上色。",
                     "The source file mixes number formats and renamed types. Without the skill, titles ran 63 to 65 characters with whole-number percentages; with it, titles fit in 30 characters and every change is coloured by good or bad."),
    },
}
DOC_LABEL = {"one-pager": ("一頁式摘要", "One-page summary"), "decision-memo": ("決策備忘錄", "Decision memo")}
ARM_LABEL = {"bare": ("不裝規範", "Without skill"), "spec": ("裝規範", "With skill")}
MARK = MARK | {"B1", "B2", "B3", "D1", "D2"}

CSS = r"""
:root {
  color-scheme: light dark;
  --font-sans: "Noto Sans TC", "PingFang TC", "Microsoft JhengHei", sans-serif;
  --fs-kpi: 30px; --fs-h1: 26px; --fs-h2: 18px; --fs-body: 15px; --fs-small: 13px; --fs-tiny: 12px;
  --lh-body: 1.75; --lh-tight: 1.35;
  --sp-1: 4px; --sp-2: 8px; --sp-3: 12px; --sp-4: 16px; --sp-5: 24px; --sp-6: 32px; --sp-7: 48px;
  --ink: #1A1D23; --ink-2: #4A5160; --muted: #646C7B;
  --line: #E3E6EB; --surface: #F6F7F9; --bg: #FFFFFF;
  --series: #B8C0CC; --series-2: #D5DAE1;
  --accent: #1F4E79; --accent-soft: #E8EEF5;
  --good: #277230; --bad: #C8102E; --neutral: #646C7B;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --ink: #E8EBF0; --ink-2: #B6BDC9; --muted: #8E97A7; --line: #2D333C; --surface: #1E2229; --bg: #16191E;
    --series: #566070; --series-2: #3C4350; --accent: #7DB3E8; --accent-soft: #1D2D3F;
    --good: #5CBF62; --bad: #FF7373; --neutral: #8E97A7;
  }
}
:root[data-theme="dark"] {
  color-scheme: dark;
  --ink: #E8EBF0; --ink-2: #B6BDC9; --muted: #8E97A7; --line: #2D333C; --surface: #1E2229; --bg: #16191E;
  --series: #566070; --series-2: #3C4350; --accent: #7DB3E8; --accent-soft: #1D2D3F;
  --good: #5CBF62; --bad: #FF7373; --neutral: #8E97A7;
}
:root[data-theme="light"] { color-scheme: light; }
html:not([data-lang="en"]) [lang|="en"]:not(html) { display: none !important; }
html[data-lang="en"] [lang|="zh"]:not(html) { display: none !important; }
.topbar { display: flex; justify-content: flex-end; gap: var(--sp-2); max-width: 1200px; margin: 0 auto; padding: var(--sp-3) var(--sp-5) 0; }
.topbar button { font: inherit; font-size: var(--fs-small); color: var(--accent); background: var(--bg); border: 1px solid var(--line); padding: var(--sp-1) var(--sp-3); cursor: pointer; }
.frame-note { font-size: var(--fs-tiny); color: var(--muted); margin: 0 0 var(--sp-3); }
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
.frame-box { background: #FFFFFF; }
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

HEAD_JS = r"""
(function () {
  var d = document.documentElement;
  function get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function put(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  var lang = get('da-lang') || ((navigator.language || '').toLowerCase().indexOf('zh') === 0 ? 'zh' : 'en');
  var theme = get('da-theme');
  var titles = { zh: document.title, en: d.getAttribute('data-title-en') || document.title };
  function apply() {
    d.setAttribute('data-lang', lang);
    d.setAttribute('lang', lang === 'en' ? 'en' : 'zh-Hant-TW');
    if (theme) { d.setAttribute('data-theme', theme); } else { d.removeAttribute('data-theme'); }
    document.title = titles[lang];
  }
  apply();
  document.addEventListener('click', function (e) {
    var b = e.target.closest ? e.target.closest('[data-toggle]') : null;
    if (!b) { return; }
    if (b.getAttribute('data-toggle') === 'lang') {
      lang = lang === 'en' ? 'zh' : 'en'; put('da-lang', lang);
    } else {
      var dark = theme ? theme === 'dark' : window.matchMedia('(prefers-color-scheme: dark)').matches;
      theme = dark ? 'light' : 'dark'; put('da-theme', theme);
    }
    apply();
  });
})();
"""

JS = r"""
(function () {
  var data = JSON.parse(document.getElementById('scenario-data').textContent);
  var state = { arm: 'spec', run: 1, mode: 'toggle' };
  var panes = document.getElementById('panes');

  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function t(zh, en) { return '<span lang="zh-Hant-TW">' + zh + '</span><span lang="en">' + en + '</span>'; }

  function paneHTML(arm, run) {
    var r = data.arms[arm].runs[run - 1];
    var list = r.fails.map(function (f) { return esc(f.id + ' ' + f.name); }).join('、');
    var fails = r.fails.length ? t('未過：' + list, 'Failed: ' + r.fails.map(function (f) { return esc(f.id); }).join(', ')) : t('全部通過', 'All checks pass');
    var src = '../examples/' + data.id + '/' + arm + '-' + run + '.html';
    var armLabel = arm === 'spec' ? t('裝規範', 'With skill') : t('不裝規範', 'Without skill');
    return '<div class="pane"><div class="pane-head">' +
      '<div><span class="arm ' + arm + '">' + armLabel + '・' + t('第 ' + run + ' 次', 'run ' + run) + '</span> ' +
      '<a class="open-link" href="' + src + '" target="_blank" rel="noopener">' + t('另開完整頁面', 'Open full page') + '</a></div>' +
      '<div class="score-line">' + t('檢查器通過 ' + r.pass + ' / ' + r.applicable + ' 項；扣掉只看標記與只有規範要求的 10 項後 ' + r.visible_pass + ' / ' + r.visible_applicable,
                                   'Checker: ' + r.pass + ' / ' + r.applicable + ' pass; ' + r.visible_pass + ' / ' + r.visible_applicable + ' without the 10 markup and skill-only checks') + '</div>' +
      '<div class="fails">' + fails + '</div></div>' +
      '<div class="frame-box"><iframe sandbox="allow-same-origin" loading="lazy" title="' + esc(data.title) + '" src="' + src + '"></iframe></div></div>';
  }

  function sync(f) {
    try {
      var r = f.contentDocument.documentElement, h = document.documentElement;
      r.setAttribute('data-lang', h.getAttribute('data-lang') || 'zh');
      var th = h.getAttribute('data-theme');
      if (th) { r.setAttribute('data-theme', th); } else { r.removeAttribute('data-theme'); }
    } catch (e) {}
  }

  function fit() {
    Array.prototype.forEach.call(panes.querySelectorAll('.frame-box'), function (box) {
      var f = box.querySelector('iframe');
      sync(f);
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
  new MutationObserver(function () { setTimeout(fit, 0); })
    .observe(document.documentElement, { attributes: true, attributeFilter: ['data-lang', 'data-theme'] });
  window.addEventListener('resize', fit);
  render();
})();
"""


def e(s):
    return html.escape(str(s), quote=True)


def t(zh, en=None):
    """一段文字的兩種語言；傳 tuple 或兩個字串。"""
    if isinstance(zh, tuple):
        zh, en = zh
    if en is None:
        return e(zh)
    return f'<span lang="zh-Hant-TW">{zh}</span><span lang="en">{en}</span>'


def te(v):
    """跟 t 一樣，但先跳脫。"""
    if isinstance(v, tuple):
        return t(e(v[0]), e(v[1]))
    return e(v)


def zh(v):
    return v[0] if isinstance(v, tuple) else v


def en(v):
    return v[1] if isinstance(v, tuple) else v


def load():
    summ = json.loads((SRC / "summary.json").read_text(encoding="utf-8"))
    for s in summ:
        for arm in ("bare", "spec"):
            for i, r in enumerate(s["arms"][arm]["runs"], 1):
                v = list(json.loads((SRC / s["id"] / "reports" / f"check-{arm}-{i}.json").read_text(encoding="utf-8")).values())[0]
                r["fails"] = [{"id": c["id"], "name": c["name"]} for c in v if c["status"] == "fail"]
                core = [c for c in v if c["status"] in ("pass", "fail", "warn") and c["id"] not in MARK]
                r["visible_pass"] = sum(c["status"] == "pass" for c in core)
                r["visible_applicable"] = len(core)
        s["prompt"] = (SRC / s["id"] / "prompt.md").read_text(encoding="utf-8").strip()
        s.update(META[s["id"]])
    return summ


def head(title, depth, desc="", title_en=""):
    pre = "../" * depth
    desc = f'<meta name="description" content="{e(desc)}">\n' if desc else ""
    return f"""<!DOCTYPE html>
<html lang="zh-Hant-TW" data-title-en="{e(title_en or title)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
{desc}<script src="{pre}assets/theme.js"></script>
<link rel="stylesheet" href="{pre}assets/site.css">
</head>
<body>
<nav class="topbar" aria-label="Display">
<button type="button" data-toggle="lang">{t("English", "中文")}</button>
<button type="button" data-toggle="theme">{t("深色／淺色", "Dark / light")}</button>
</nav>
"""


def rate(r):
    return r["visible_pass"] / r["visible_applicable"]


def bar_chart(summ):
    W, rowh, left, right = 720, 56, 210, 60
    H = 24 + rowh * len(summ) + 24
    plot = W - left - right
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Pass rate by scenario">']
    for v in (0, 25, 50, 75, 100):
        x = left + plot * v / 100
        out.append(f'<line class="grid" x1="{x}" y1="16" x2="{x}" y2="{H - 20}"/>')
        out.append(f'<text x="{x}" y="{H - 4}" text-anchor="middle">{v}%</text>')
    for k, s in enumerate(summ):
        y0 = 24 + rowh * k
        for lg, txt in (("zh-Hant-TW", zh(s["short"])), ("en", en(s["short"]))):
            out.append(f'<text class="label" x="{left - 12}" y="{y0 + 24}" text-anchor="end" lang="{lg}">{e(txt)}</text>')
        for j, arm in enumerate(("bare", "spec")):
            rs = s["arms"][arm]["runs"]
            v = sum(rate(r) for r in rs) / len(rs) * 100
            y = y0 + 6 + j * 22
            cls = "s-key" if arm == "spec" else "s-base"
            out.append(f'<rect class="{cls}" x="{left}" y="{y}" width="{plot * v / 100:.1f}" height="16"/>')
            lab = "label-key" if arm == "spec" else "label"
            out.append(f'<text class="{lab}" x="{left + plot * v / 100 + 6:.1f}" y="{y + 13}">{v:.1f}%</text>')
    out.append("</svg>")
    return "".join(out)


def build_index(summ):
    bare_rates = [rate(r) for s in summ for r in s["arms"]["bare"]["runs"]]
    spec_rates = [rate(r) for s in summ for r in s["arms"]["spec"]["runs"]]
    bare_diff = [s["arms"]["bare"]["differ"] for s in summ]
    spec_diff = [s["arms"]["spec"]["differ"] for s in summ]
    n_spec = len(spec_rates)
    n_full = sum(1 for s in summ for r in s["arms"]["spec"]["runs"] if r["pass"] == r["applicable"])
    title = ("資料分析師技能包：前後對照展示", "data-analyst-skills: before and after")
    p = [head(title[0], 0, "資料分析師技能包的前後對照展示頁：四個公開資料集，比較 AI agent 不裝與裝了報表規範時寫出的報表。"
                          " Before/after showcase of the data-analyst skill pack on four public datasets.", title[1])]
    p.append('<div class="wrap">')
    p.append('<div class="page">')
    p.append('<p class="eyebrow">' + t("資料分析師技能包・報表外觀規範 v0.2・繁中與英文、淺色與深色",
                                         "data-analyst-skills · appearance spec v0.2 · Chinese and English, light and dark") + '</p>')
    p.append('<h1>' + t(f"裝了規範的 {n_spec} 份報表全部通過，跑兩次幾乎一模一樣",
                         f"All {n_spec} reports made with the skill pass every check, and reruns barely differ") + '</h1>')
    p.append('<p class="lede">' + t(
        f"我們用 {len(summ)} 個公開資料集各出一題，讓同一個 agent 在不裝和裝了規範的情況下各寫兩次，再用同一支檢查器逐條比對。"
        f"不裝的報表每次長得不一樣；裝了以後 {n_full} 份全部通過，而且每份都能切換中英文和深淺色。",
        f"We set one task on each of {len(summ)} public datasets and had the same agent write it twice without the skill and twice with it, "
        f"then ran the same checker on every report. Without the skill the reports look different every time; with it all {n_full} pass, "
        f"and each one switches between Chinese and English and between light and dark.") + '</p>')
    p.append('<section class="kpis">')
    p.append(f'<div class="kpi"><div class="kpi-label">{t("不裝規範的通過率", "Pass rate without the skill")}</div><div class="kpi-value">{min(bare_rates) * 100:.1f}–{max(bare_rates) * 100:.1f}<span class="kpi-unit">%</span></div><div class="kpi-note">{t(f"{len(bare_rates)} 份輸出", f"{len(bare_rates)} reports")}</div></div>')
    p.append(f'<div class="kpi is-key"><div class="kpi-label">{t("裝規範的通過率", "Pass rate with the skill")}</div><div class="kpi-value">100.0<span class="kpi-unit">%</span></div><div class="kpi-note">{t(f"{n_full} / {n_spec} 份全過", f"{n_full} / {n_spec} pass everything")}</div></div>')
    p.append(f'<div class="kpi"><div class="kpi-label">{t("兩次不一致的檢查項", "Checks that differ between runs")}</div><div class="kpi-value">{min(bare_diff)}–{max(bare_diff)}<span class="kpi-unit">→ {min(spec_diff)}–{max(spec_diff)}</span></div><div class="kpi-note">{t("不裝 → 裝規範", "without → with")}</div></div>')
    p.append(f'<div class="kpi"><div class="kpi-label">{t("公開資料集", "Public datasets")}</div><div class="kpi-value">{len(summ)}</div><div class="kpi-note">{t("含 1 個台灣政府資料", "including 1 from the Taiwan government")}</div></div>')
    p.append('</section>')
    p.append('<figure class="chart"><figcaption>' + t("四個情境都一樣：不裝規範最多過六成，裝了全過", "Same in all four: without the skill at most 60% pass; with it, all do")
             + '<span class="unit">' + t("單位：檢查項通過率（兩次平均，不含只看標記與只有規範要求的 10 項）；灰色為不裝規範，藍色為裝規範",
                                         "Unit: share of checks passed (mean of 2 runs, excluding the 10 markup and skill-only checks); grey without, blue with the skill")
             + '</span></figcaption>')
    p.append(bar_chart(summ))
    p.append('</figure>')
    p.append('</div>')

    p.append('<h2>' + t("四個情境，點進去看前後對照", "Four scenarios: open one to compare") + '</h2>')
    p.append('<div class="cards">')
    for s in summ:
        b = s["arms"]["bare"]; sp = s["arms"]["spec"]
        bs = "、".join(f'{r["pass"]}/{r["applicable"]}' for r in b["runs"])
        ss = "、".join(f'{r["pass"]}/{r["applicable"]}' for r in sp["runs"])
        bd, sd = b["differ"], sp["differ"]
        p.append(f'<a class="card" href="s/{s["id"]}.html"><h3>{te(s["title"])}</h3>'
                 f'<div class="meta">{te(s["dataset"])}・{te(DOC_LABEL[s["doc"]])}・{t("給" + e(zh(s["reader_label"])), "for " + e(en(s["reader_label"])))}</div>'
                 f'<div class="score"><div>{te(ARM_LABEL["bare"])}<strong>{bs}</strong>{t(f"不一致 {bd} 項", f"{bd} differ")}</div>'
                 f'<div class="spec">{te(ARM_LABEL["spec"])}<strong>{ss}</strong>{t(f"不一致 {sd} 項", f"{sd} differ")}</div></div>'
                 f'<p>{te(s["takeaway"])}</p></a>')
    p.append('</div>')

    p.append('<div class="page" style="margin-top: 24px">')
    p.append('<h2>' + t("資料授權：三份可以直接附在 repo，IBM 的只附下載腳本", "Data licences: three can be bundled; IBM's comes as a download script") + '</h2>')
    p.append('<div class="table-wrap"><table><thead><tr>' + "".join(f"<th>{t(a, b)}</th>" for a, b in (
        ("情境", "Scenario"), ("資料集", "Dataset"), ("授權", "Licence"), ("可再散布", "Redistribution"), ("來源", "Source"))) + '</tr></thead><tbody>')
    for s in summ:
        p.append(f'<tr><td>{te(s["short"])}</td><td>{te(s["dataset"])}</td><td>{te(s["licence"])}</td><td>{te(s["redist"])}</td><td>{te(s["source"])}</td></tr>')
    p.append('</tbody></table></div>')
    p.append('<p class="table-unit">' + t("授權於 2026 年 12 月 19 日在各資料來源頁確認；每個資料夾的 SOURCE.md 有完整出處與姓名標示。",
                                            "Licences checked on each source page on Dec 19, 2026; each data folder's SOURCE.md has the full attribution.") + '</p>')
    p.append('</div>')

    p.append('<div class="page">')
    p.append('<h2>' + t("怎麼測的，還有沒證明的事", "How we tested, and what isn't proven") + '</h2><ul>')
    items = [
        ("受測者是同一個 Claude 模型的子代理，每份輸出各自一個乾淨的工作資料夾，題目和資料完全相同；「裝規範」那組多給了技能資料夾並要求交付前自我檢查。每組各跑 2 次。",
         "The agent is the same Claude model each time, in a clean folder with the same task and data; the with-skill runs also get the skill folder and are told to self-check. Two runs per group."),
        ("檢查器不用 LLM、不開瀏覽器，同一份檔案永遠得到同一個結果。雙語報表會對中文、英文 × 淺色、深色四種組合各跑一次。",
         "The checker uses no LLM and no browser, so a file always gets the same result. Bilingual reports are checked four times: Chinese and English, each in light and dark."),
        ("雙語和深色是技能的選用功能，這些範例都開了；題目沒有要求英文版和深色，不裝的那組也不知道規範要的標記，所以圖和卡片上的通過率扣掉了這 10 項。",
         "Bilingual and dark are optional features of the skill, turned on in these examples. The task doesn't ask for English or a dark theme, and the without-skill agent can't know the spec's markup, so the rates in the chart leave those 10 checks out."),
        ("規範和檢查器是同一個作者寫的，裝規範的那組等於拿到考卷；這裡證明的是規範能被穩定照做，不是這套外觀一定比較好看。美感和英文寫得好不好，需要人來評。",
         "The spec and the checker have the same author, so the with-skill group effectively has the answer key. This shows the spec is followed reliably, not that the design is better. Looks and the quality of the English need human review."),
        ("規範管外觀，不管分析：同一題兩次的數字仍可能不同，例如零售情境裝規範的兩份年增率分別是 2.7% 和 2.9%。",
         "The spec controls appearance, not analysis: two runs can still report different numbers, for example 2.7% and 2.9% growth in the retail scenario."),
        ("不裝規範的報表只有中文、只有淺色，所以切換語言或主題時它們不會變。",
         "Reports made without the skill are Chinese-only and light-only, so the language and theme switches don't change them."),
    ]
    for a, b in items:
        p.append(f'<li>{t(e(a), e(b))}</li>')
    p.append('</ul></div>')

    p.append('<footer class="notes">')
    p.append('<p>' + t("Online Retail II、Bike Sharing：UCI Machine Learning Repository，CC BY 4.0。Bike Sharing 引用 Fanaee-T, H. and Gama, J. (2013), Progress in Artificial Intelligence.",
                       "Online Retail II, Bike Sharing: UCI Machine Learning Repository, CC BY 4.0. Bike Sharing: Fanaee-T, H. and Gama, J. (2013), Progress in Artificial Intelligence.") + '</p>')
    p.append('<p>' + t("歷年國內主要遊憩據點類型遊客人數月別統計：本資料由交通部觀光署提供，取自政府資料開放平臺，依政府資料開放授權條款第 1 版使用。",
                       "Visitors at major attractions by type and month: provided by the Tourism Administration, Ministry of Transportation and Communications (Taiwan), from data.gov.tw, under the Open Government Data License v1.0.") + '</p>')
    p.append('<p>' + t("Telco Customer Churn：IBM 範例資料，取自 IBM/telco-customer-churn-on-icp4d；本站只展示分析結果，不附資料檔。",
                       "Telco Customer Churn: IBM sample data from IBM/telco-customer-churn-on-icp4d; this site shows results only and doesn't host the data.") + '</p>')
    p.append('<p>' + t("程式碼 MIT；由 IBCS 改寫的規則文件 CC BY-SA 4.0。範例報表由 AI 產生，數字未經人工逐一核對。",
                       "Code MIT; rule documents adapted from IBCS CC BY-SA 4.0. Example reports were written by AI and their numbers have not been checked by hand.") + '</p>')
    p.append('</footer></div></body></html>')
    (OUT / "index.html").write_text("\n".join(p), encoding="utf-8")


def build_scenario(s):
    data = {"id": s["id"], "title": zh(s["title"]), "arms": s["arms"]}
    p = [head(zh(s["title"]), 1, title_en=en(s["title"]))]
    p.append('<div class="wrap">')
    p.append('<p class="eyebrow"><a href="../index.html">' + t("← 全部情境", "← All scenarios") + '</a></p>')
    p.append(f'<h1>{te(s["title"])}</h1>')
    p.append(f'<p class="lede">{te(s["takeaway"])}</p>')
    b = s["arms"]["bare"]; sp = s["arms"]["spec"]
    p.append('<div class="facts">')
    p.append(f'<div><span>{t("資料集", "Dataset")}</span>{te(s["dataset"])}（{te(s["rows"])}）</div>')
    p.append(f'<div><span>{t("授權", "Licence")}</span>{te(s["licence"])}・{te(s["redist"])}</div>')
    p.append(f'<div><span>{t("文件與讀者", "Document and reader")}</span>{te(DOC_LABEL[s["doc"]])}・{te(s["reader_label"])}</div>')
    p.append(f'<div><span>{t("兩次不一致的檢查項", "Checks that differ between runs")}</span>'
             + t(f'不裝 {b["differ"]} 項 → 裝規範 {sp["differ"]} 項（共 {b["total"]} 項）', f'{b["differ"]} without → {sp["differ"]} with (of {b["total"]})') + '</div>')
    p.append('</div>')
    p.append(f'<details class="prompt"><summary>{t("兩組拿到的題目（完全相同，原文是中文）", "The task both groups got (identical, written in Chinese)")}</summary><pre>{e(s["prompt"])}</pre></details>')
    p.append('<div class="controls">')
    p.append(f'<div class="seg" role="group" aria-label="View"><button data-set="mode" data-val="toggle">{t("切換", "Switch")}</button><button data-set="mode" data-val="side">{t("並排", "Side by side")}</button></div>')
    p.append(f'<div class="seg" id="arm-seg" role="group" aria-label="Group"><button data-set="arm" data-val="bare">{te(ARM_LABEL["bare"])}</button><button data-set="arm" data-val="spec">{te(ARM_LABEL["spec"])}</button></div>')
    p.append(f'<div class="seg" role="group" aria-label="Run"><button data-set="run" data-val="1">{t("第 1 次", "Run 1")}</button><button data-set="run" data-val="2">{t("第 2 次", "Run 2")}</button></div>')
    p.append('</div>')
    p.append('<p class="frame-note">' + t("右上角切換語言和深淺色時，裝規範的報表會跟著換；不裝規範的報表只有中文、淺色。",
                                            "The language and theme switches at the top also switch the with-skill reports; reports made without the skill are Chinese-only and light-only.") + '</p>')
    p.append('<div id="panes" class="panes"></div>')
    p.append('<noscript><ul>' + "".join(
        f'<li><a href="../examples/{s["id"]}/{arm}-{i}.html">{te(ARM_LABEL[arm])}・{t(f"第 {i} 次", f"run {i}")}</a></li>'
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
    (OUT / "assets" / "theme.js").write_text(HEAD_JS.strip() + "\n", encoding="utf-8")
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
