#!/usr/bin/env python3
"""報表外觀檢查器 v0.2：讀最終 HTML，逐條回報 reference/appearance.md 的規則。

不用 LLM、不開瀏覽器、只用標準函式庫，同一份檔案永遠得到同一個結果。
雙語與深色是選用的：報表有 <html data-langs="zh-TW en-US"> 時，對每種語言各跑一次並檢查
雙語成對與數字一致（B）；有深色 token 時，淺色、深色各跑一次並檢查深色 token（D1）。
每項取最差的結果。對比度（D2）一律檢查淺色，有深色時也檢查深色。

用法：
  python3 check_appearance.py output.html [--doc one-pager] [--reader exec]
                              [--preset zh-TW] [--brand brand.json] [--json]
  python3 check_appearance.py compare a.html b.html [...]   # 跨次一致性

結束碼：任何 fail 回 1，否則 0（compare 模式一律 0）。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRESET_DIR = HERE.parent / "reference" / "presets"

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "param", "source", "track", "wbr"}
CJK = r"\u3400-\u4dbf\u4e00-\u9fff"
CJK_RE = re.compile(f"[{CJK}]")


# ---------------------------------------------------------------- HTML tree
class Node:
    __slots__ = ("tag", "attrs", "children", "parent", "text")

    def __init__(self, tag, attrs=None, parent=None, text=None):
        self.tag, self.attrs, self.parent, self.text = tag, dict(attrs or {}), parent, text
        self.children = []

    def classes(self):
        return set((self.attrs.get("class") or "").split())

    def iter(self):
        yield self
        for c in self.children:
            if c.tag != "#text":
                yield from c.iter()

    def find_all(self, pred):
        return [n for n in self.iter() if pred(n)]

    def text_nodes(self, skip=("style", "script", "title", "head")):
        for c in self.children:
            if c.tag == "#text":
                yield c
            elif c.tag not in skip:
                yield from c.text_nodes(skip)

    def get_text(self, skip=("style", "script", "title", "head"), sep=""):
        return sep.join(t.text for t in self.text_nodes(skip))

    def ancestors(self):
        n = self.parent
        while n is not None:
            yield n
            n = n.parent


class TreeBuilder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root")
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.cur)
        self.cur.children.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.parent is not None:
            self.cur = n.parent

    def handle_data(self, data):
        if data:
            self.cur.children.append(Node("#text", parent=self.cur, text=data))


# ---------------------------------------------------------------- CSS
def strip_comments(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def parse_css(css, media=""):
    """回傳 [(media, selector, [(prop, value)])]，@media 內的規則帶 media 前綴。"""
    css = strip_comments(css)
    out, i, n = [], 0, len(css)
    while i < n:
        j = css.find("{", i)
        if j < 0:
            break
        prelude = css[i:j].strip()
        depth, k = 1, j + 1
        while k < n and depth:
            if css[k] == "{":
                depth += 1
            elif css[k] == "}":
                depth -= 1
            k += 1
        body = css[j + 1:k - 1]
        if prelude.startswith("@media") or prelude.startswith("@supports"):
            out.extend(parse_css(body, prelude))
        else:
            out.append((media, prelude, parse_decls(body)))
        i = k
    return out


def parse_decls(body):
    decls = []
    for part in re.split(r";(?![^(]*\))", body):
        if ":" in part:
            p, v = part.split(":", 1)
            decls.append((p.strip().lower(), v.strip()))
    return decls


def resolve(value, vars_, depth=0):
    if depth > 10:
        return value

    def rep(m):
        name, fallback = m.group(1), m.group(2)
        if name in vars_:
            return resolve(vars_[name], vars_, depth + 1)
        return fallback.strip() if fallback else ""
    return re.sub(r"var\(\s*(--[\w-]+)\s*(?:,([^)]*))?\)", rep, value)


NAMED = {"white": (255, 255, 255), "black": (0, 0, 0), "red": (255, 0, 0), "green": (0, 128, 0),
         "blue": (0, 0, 255), "orange": (255, 165, 0), "gray": (128, 128, 128), "grey": (128, 128, 128),
         "silver": (192, 192, 192), "navy": (0, 0, 128), "teal": (0, 128, 128), "purple": (128, 0, 128),
         "yellow": (255, 255, 0), "gold": (255, 215, 0), "crimson": (220, 20, 60),
         "darkred": (139, 0, 0), "darkgreen": (0, 100, 0), "steelblue": (70, 130, 180),
         "lightgray": (211, 211, 211), "lightgrey": (211, 211, 211), "whitesmoke": (245, 245, 245)}
COLOR_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)|\b(" + "|".join(NAMED) + r")\b", re.I)
COLOR_PROPS = {"color", "background", "background-color", "border", "border-top", "border-bottom",
               "border-left", "border-right", "border-color", "border-top-color", "border-left-color",
               "outline", "fill", "stroke", "stop-color", "box-shadow", "text-decoration-color",
               "column-rule", "accent-color"}


def to_rgb(tok):
    t = tok.strip().lower()
    if t in NAMED:
        return NAMED[t]
    if t.startswith("#"):
        h = t[1:]
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h[:3])
        elif len(h) in (6, 8):
            h = h[:6]
        else:
            return None
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.match(r"rgba?\(([^)]*)\)", t)
    if m:
        nums = re.findall(r"[\d.]+%?", m.group(1))[:3]
        try:
            return tuple(round(float(x[:-1]) * 2.55) if x.endswith("%") else round(float(x)) for x in nums)
        except ValueError:
            return None
    return None


def colors_in(value):
    out = []
    for m in COLOR_RE.finditer(value):
        rgb = to_rgb(m.group(0))
        if rgb and len(rgb) == 3:
            out.append(rgb)
    return out


def hexs(rgb):
    return "#%02X%02X%02X" % rgb


def dist(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def neutral(rgb):
    return max(rgb) - min(rgb) <= 12


def px(v, base=15.0):
    m = re.match(r"\s*([\d.]+)\s*(px|pt|rem|em)?", v)
    if not m:
        return None
    n, unit = float(m.group(1)), (m.group(2) or "px")
    return {"px": n, "pt": n * 4 / 3, "rem": n * 16, "em": n * base}[unit]


# ---------------------------------------------------------------- document model
def lang_matches(value, preset):
    v = (value or "").strip().lower()
    codes = [c.lower() for c in preset["lang"]]
    return v in codes or v.split("-")[0] == codes[0].split("-")[0]


def is_dark_rule(media, sel):
    return ("prefers-color-scheme" in media and "dark" in media) or re.search(r"data-theme\s*=\s*['\"]?dark", sel)


def split_vars(rules):
    """回傳（淺色 vars、深色 vars）。列印用的規則不算。"""
    light, dark = {}, {}
    for media, sel, decls in rules:
        if "print" in media:
            continue
        target = dark if is_dark_rule(media, sel) else (light if not media else None)
        if target is None:
            continue
        for p, v in decls:
            if p.startswith("--"):
                target[p] = v
    return light, dark


class Doc:
    def __init__(self, path, preset, brand, doc_kind=None, reader=None, lang=None, theme="light",
                 font_stack=None, exec_audiences=None):
        self.path = Path(path)
        raw = self.path.read_text(encoding="utf-8", errors="replace")
        tb = TreeBuilder()
        tb.feed(raw)
        self.raw, self.root = raw, tb.root
        self.html = next((n for n in self.root.iter() if n.tag == "html"), self.root)
        self.preset, self.theme, self.lang = preset, theme, lang
        if lang:
            self._prune(preset)
        self.colors = dict(preset["colors_dark"] if theme == "dark" else preset["colors"])
        for k in ("accent", "accent_soft"):
            bk = k + ("_dark" if theme == "dark" else "")
            if brand.get(bk):
                self.colors[k] = brand[bk]
        self.exec_audiences = exec_audiences or preset.get("exec_audiences", [])
        self.font_stack = brand.get("font_stack") or font_stack or preset["font_stack"]
        self.year_style = brand.get("year_style") or preset["year_style"]
        self.delta_color = brand.get("delta_color") or preset["delta_color"]
        self.doc_kind = doc_kind or self.html.attrs.get("data-doc") or "one-pager"
        self.reader = reader or self.html.attrs.get("data-reader") or "manager"

        styles = [n.get_text(skip=()) for n in self.root.iter() if n.tag == "style"]
        self.css_text = "\n".join(styles)
        self.rules = parse_css(self.css_text)
        self.light_vars, self.dark_vars = split_vars(self.rules)
        self.vars = dict(self.light_vars)
        if theme == "dark":
            self.vars.update(self.dark_vars)
        self.inline = []  # (node, [(prop, value)])
        for n in self.root.iter():
            if n.attrs.get("style"):
                self.inline.append((n, parse_decls(n.attrs["style"])))
                for p, v in self.inline[-1][1]:
                    if p.startswith("--"):
                        self.vars.setdefault(p, v)
        self.palette = {k: to_rgb(v) for k, v in self.colors.items()}
        self.class_colors = self._class_colors()

        body_skip = ("style", "script", "title", "head")
        self.text_all = self.root.get_text(body_skip)
        self.footers = [n for n in self.root.iter() if n.tag == "footer"]
        self.svgs = [n for n in self.root.iter() if n.tag == "svg"]

    def _prune(self, preset):
        """只留這個語言：拿掉 lang 屬性屬於其他語言的元素（html 本身除外）。"""
        def walk(n):
            keep = []
            for c in n.children:
                if c.tag != "#text" and c.tag != "html" and c.attrs.get("lang") and not lang_matches(c.attrs["lang"], preset):
                    continue
                if c.tag != "#text":
                    walk(c)
                keep.append(c)
            n.children = keep
        walk(self.root)
        code = preset["lang"][0]
        alt_title = self.html.attrs.get("data-title-" + code.split("-")[0])
        if alt_title and not lang_matches(self.html.attrs.get("lang", ""), preset):
            for n in self.root.iter():
                if n.tag == "title":
                    n.children = [Node("#text", parent=n, text=alt_title)]
        self.html.attrs["lang"] = code if not lang_matches(self.html.attrs.get("lang", ""), preset) \
            else self.html.attrs["lang"]

    # 用到的顏色（只算「使用」，不算自訂屬性的定義）
    def used_colors(self):
        used = []
        for media, sel, decls in self.rules:
            if sel.startswith("@") or "print" in media:
                continue
            for p, v in decls:
                if p.startswith("--"):
                    continue
                if p in COLOR_PROPS or "color" in p or p.startswith("border") or p == "background-image":
                    used += [(c, f"css {sel[:40]} {p}") for c in colors_in(resolve(v, self.vars))]
        for node, decls in self.inline:
            for p, v in decls:
                if not p.startswith("--"):
                    used += [(c, f"style <{node.tag}> {p}") for c in colors_in(resolve(v, self.vars))]
        for n in self.root.iter():
            for a in ("fill", "stroke", "stop-color", "color"):
                if a in n.attrs and n.attrs[a]:
                    used += [(c, f"<{n.tag} {a}>") for c in colors_in(resolve(n.attrs[a], self.vars))]
        return used

    def _class_colors(self):
        m = {}
        for media, sel, decls in self.rules:
            for part in sel.split(","):
                last = part.strip().split()[-1] if part.strip() else ""
                for cls in re.findall(r"\.([\w-]+)", last):
                    for p, v in decls:
                        if p in ("fill", "stroke", "color", "background", "background-color"):
                            m.setdefault(cls, []).extend(colors_in(resolve(v, self.vars)))
        return m

    def palette_name(self, rgb, tol=10):
        best = min(self.palette.items(), key=lambda kv: dist(kv[1], rgb))
        return best[0] if dist(best[1], rgb) <= tol else None

    def sections(self):
        return [n for n in self.root.iter() if n.attrs.get("data-role")]


# ---------------------------------------------------------------- checks
def R(id_, name, status, observed, detail="", cmp="status"):
    return {"id": id_, "name": name, "status": status, "observed": observed, "detail": detail, "cmp": cmp}


def norm_stack(s):
    return ",".join(x.strip().strip("'\"").lower() for x in s.split(",") if x.strip())


def body_decl(d, prop):
    val = None
    for media, sel, decls in d.rules:
        if media:
            continue
        sels = [s.strip() for s in sel.split(",")]
        if any(s in ("body", "html", ":root", "html, body") for s in sels):
            for p, v in decls:
                if p == prop:
                    val = resolve(v, d.vars)
                elif p == "font":
                    rv = resolve(v, d.vars)
                    if prop == "font-family":
                        m = re.search(r"\d[\w.%]*(?:/[\d.]+\w*)?\s+(.+)$", rv)
                        if m:
                            val = m.group(1)
                    if prop == "line-height":
                        m = re.search(r"/\s*([\d.]+\w*)", rv)
                        if m:
                            val = m.group(1)
    return val


# 文字裡的增減值：▲▼ 加數字，或帶正負號的百分比、百分點（不含 2011–2012 這種範圍）
DELTA_TEXT_RE = re.compile(r"[▲▼△▽]\s*\d|(?:^|[\s（(：:，,])[+＋−-]\s?\d[\d,.]*\s*(?:%|％|個百分點|pp\b|percentage points?)")


def visible_text_nodes(d, exclude_tags=()):
    skip = ("style", "script", "title", "head") + tuple(exclude_tags)
    return [t for t in d.root.text_nodes(skip)]


def not_in_footer(t):
    return not any(a.tag == "footer" for a in t.ancestors())


def char_len(s):
    return len(re.sub(r"\s", "", s))


def check(d):
    P = d.preset
    out = []
    A = d.html.attrs
    title = next((n.get_text(skip=()) for n in d.root.iter() if n.tag == "title"), "").strip()
    h1s = [n for n in d.root.iter() if n.tag == "h1"]
    h1 = re.sub(r"\s+", " ", h1s[0].get_text()).strip() if h1s else ""

    # ---- M 文件骨架
    lang = A.get("lang", "")
    out.append(R("M1", "lang 屬性", "pass" if lang in P["lang"] else "fail", lang or "（無）", cmp="observed"))
    has_vp = any(n.tag == "meta" and n.attrs.get("name") == "viewport" for n in d.root.iter())
    same = bool(title) and re.sub(r"\s", "", title) == re.sub(r"\s", "", h1)
    out.append(R("M2", "viewport 與 title＝h1", "pass" if has_vp and same else "fail",
                 f"viewport={'有' if has_vp else '無'}，title{'＝' if same else '≠'}h1"))
    miss = [k for k in ("data-doc", "data-preset", "data-reader") if not A.get(k)]
    out.append(R("M3", "html 參數", "pass" if not miss else "fail",
                 "齊全" if not miss else "缺 " + "、".join(miss)))
    ext = []
    for n in d.root.iter():
        if n.tag == "link" and "stylesheet" in (n.attrs.get("rel") or ""):
            ext.append("外部 CSS")
        if n.tag == "script" and n.attrs.get("src"):
            ext.append("外部 JS")
    if re.search(r"@import|url\(\s*['\"]?https?:", d.css_text):
        ext.append("外部字型或 @import")
    out.append(R("M4", "單檔、無外部資源", "pass" if not ext else "fail",
                 "無" if not ext else "、".join(sorted(set(ext)))))
    aud = next((n.attrs.get("content", "").strip() for n in d.root.iter()
                if n.tag == "meta" and n.attrs.get("name") == "audience"), "")
    execs = d.exec_audiences
    is_top = any(w in aud for w in execs) and not re.search(r"副總(?!裁)|特助|秘書|(?i:vice|assistant)", aud)
    declared = A.get("data-reader", "")
    if not aud:
        st, why = "fail", "缺 meta audience"
    elif declared == "exec" and not is_top:
        st, why = "fail", "只有董事長、執行長這一級才用 exec"
    elif is_top and declared and declared != "exec":
        st, why = "fail", "董事長、執行長這一級要用 exec"
    else:
        st, why = "pass", ""
    out.append(R("M6", "讀者職稱與 data-reader", st, f"{aud or '（無）'} → {declared or '（無）'}", why))
    notes = [n for n in d.footers if "notes" in n.classes()] or d.footers
    labels = P["footer_labels"]
    ftext = "".join(n.get_text() for n in notes)
    found = [l for l in labels if l.lower() in ftext.lower()]
    ok = bool([n for n in d.footers if "notes" in n.classes()]) and len(found) == 4
    out.append(R("M5", "頁尾 notes 四項", "pass" if ok else "fail",
                 ("footer.notes" if any("notes" in n.classes() for n in d.footers) else ("footer" if d.footers else "無頁尾"))
                 + "：" + ("、".join(found) or "無"), cmp="observed"))

    # ---- L 版面
    roles = [n.attrs["data-role"] for n in d.sections()]
    if d.doc_kind == "decision-memo":
        expected, required = ["decision", "context", "options", "evidence", "risks", "actions"], \
            ["decision", "context", "options", "evidence", "risks", "actions"]
    else:
        expected, required = ["kpis", "charts", "table", "caveats", "actions"], ["kpis", "charts", "actions"]
    order_ok = [r for r in roles if r in expected] == sorted([r for r in roles if r in expected], key=expected.index)
    req_ok = all(r in roles for r in required)
    out.append(R("L1", "區塊順序", "pass" if roles and order_ok and req_ok else "fail",
                 " → ".join(roles) if roles else "無 data-role 標記", cmp="observed"))

    kpis = [n for n in d.root.iter() if "kpi" in n.classes()]
    if not kpis:
        kpis = [n for n in d.root.iter() if n.classes() & {"metric", "stat", "kpi-card", "card"}]
    n_kpi = len(kpis)
    charts = [n for n in d.root.iter() if n.tag == "figure" and "chart" in n.classes()]
    n_chart = len(charts) if charts else len(d.svgs) + sum(1 for n in d.root.iter() if n.tag == "canvas")
    tables = [n for n in d.root.iter() if n.tag == "table" and not any(
        a.tag == "details" and "chart-data" in a.classes() for a in n.ancestors())]
    rows = max((len([r for r in t.iter() if r.tag == "tr" and r.parent.tag != "thead"]) for t in tables), default=0)
    act = next((n for n in d.sections() if n.attrs["data-role"] == "actions"), None)
    n_act = len([n for n in act.iter() if n.tag == "li"]) if act else None
    probs = []
    if d.doc_kind == "one-pager":
        lo, hi = (3, 3) if d.reader == "exec" else (3, 5)
        if not lo <= n_kpi <= hi:
            probs.append(f"KPI {n_kpi} 張")
        max_chart = 2 if d.reader == "mobile" else 3
        if not 1 <= n_chart <= max_chart:
            probs.append(f"圖 {n_chart} 張")
        if len(tables) > (0 if d.reader == "exec" else 1) or rows > 8:
            probs.append(f"表 {len(tables)} 張／{rows} 列")
    else:
        if n_chart > 4:
            probs.append(f"圖 {n_chart} 張")
    if n_act is None or not 1 <= n_act <= 3:
        probs.append(f"行動 {n_act if n_act is not None else '未標記'} 點")
    obs = f"KPI {n_kpi}、圖 {n_chart}、表 {len(tables)}（{rows} 列）、行動 {n_act if n_act is not None else '?'}"
    out.append(R("L2", "數量上限", "pass" if not probs else "fail", obs, "；".join(probs)))

    main_nodes = []
    for t in visible_text_nodes(d, ("table", "svg", "figure", "footer", "figcaption", "nav")):
        main_nodes.append(t.text)
    body = " ".join(main_nodes)
    words = len(CJK_RE.findall(body)) + len(re.findall(r"[A-Za-z]+|\d[\d,.]*", body))
    limit = P["word_limits"]["exec_one-pager"] if (d.reader == "exec" and d.doc_kind == "one-pager") \
        else P["word_limits"][d.doc_kind]
    if P.get("locale") == "en":
        words = len(re.findall(r"[A-Za-z]+(?:['’][A-Za-z]+)?|\d[\d,.]*", body))
    out.append(R("L3", "正文字數", "pass" if words <= limit else "fail", f"{words} 字（上限 {limit}）"))

    # ---- Y 字體
    fam = body_decl(d, "font-family")
    ok = fam is not None and norm_stack(fam) == norm_stack(d.font_stack)
    out.append(R("Y1", "字體堆疊", "pass" if ok else "fail", fam or "（body 未宣告）", cmp="observed"))
    lh = body_decl(d, "line-height")
    try:
        lhv = float(re.match(r"[\d.]+", lh).group(0)) if lh else None
    except AttributeError:
        lhv = None
    out.append(R("Y2", "正文行高", "pass" if lhv and lhv >= P["min_line_height"] else "fail",
                 lh or "（未宣告）", cmp="observed"))
    sizes = set()
    for media, sel, decls in d.rules:
        if "print" in media:
            continue
        for p, v in decls:
            if p == "font-size":
                sizes.add(px(resolve(v, d.vars)))
            elif p == "font":
                m = re.search(r"([\d.]+(?:px|pt|rem|em))", resolve(v, d.vars))
                if m:
                    sizes.add(px(m.group(1)))
    for node, decls in d.inline:
        for p, v in decls:
            if p == "font-size":
                sizes.add(px(resolve(v, d.vars)))
    for n in d.root.iter():
        if "font-size" in n.attrs:
            sizes.add(px(n.attrs["font-size"]))
    sizes.discard(None)
    off = sorted({round(s, 1) for s in sizes if all(abs(s - a) > 0.5 for a in P["type_scale_px"])})
    out.append(R("Y3", "字級只用 6 級", "pass" if not off else "fail",
                 f"{len(sizes)} 種字級" + (f"，規範外：{', '.join(f'{x:g}px' for x in off)}" if off else "")))
    ital = len(re.findall(r"font-style\s*:\s*italic", d.css_text))
    ital += sum(1 for n in d.root.iter() if n.tag in ("i", "em") and CJK_RE.search(n.get_text()))
    out.append(R("Y4", "中文不用斜體", "pass" if not ital else "fail", f"{ital} 處"))
    tab = "tabular-nums" in d.css_text
    out.append(R("Y5", "等寬數字", "pass" if tab else "fail", "有" if tab else "無"))

    # ---- P 顏色
    used = d.used_colors()
    offp = {}
    for rgb, where in used:
        if neutral(rgb) or d.palette_name(rgb):
            continue
        offp.setdefault(hexs(rgb), where)
    out.append(R("P1", "顏色都在調色盤", "pass" if not offp else "fail",
                 f"規範外 {len(offp)} 色" + (f"：{', '.join(list(offp)[:6])}" if offp else ""),
                 "；".join(f"{k} 在 {v}" for k, v in list(offp.items())[:6])))
    semantic = {"up", "down", "flat", "good", "bad", "neutral"}
    counts = {}
    for rgb, _ in used:
        name = d.palette_name(rgb)
        if name in semantic:
            continue
        if name in ("accent", "accent_soft"):
            key = "accent"
        elif max(rgb) - min(rgb) <= 30:   # 灰階或帶色灰，不算強調色
            continue
        else:
            key = hexs(rgb)
        counts[key] = counts.get(key, 0) + 1
    top = max(counts, key=counts.get) if counts else "（無）"
    top_hex = d.colors["accent"].upper() if top == "accent" else top
    others = [k for k in counts if k != top]
    out.append(R("P2", "唯一強調色", "pass" if top == "accent" and not others else "fail",
                 f"主色 {top_hex}" + (f"，另有 {len(others)} 個彩色：{', '.join(others[:4])}" if others else ""),
                 cmp="observed"))
    found = {}
    pats = {"good": r"\.(good|fav|favorable|favourable|better)\b", "bad": r"\.(bad|unfav|unfavorable|unfavourable|worse|alert)\b",
            "up": r"\.(up|pos|positive|increase|gain|rise|plus)\b", "down": r"\.(down|dn|neg|negative|decrease|loss|fall|minus|negt)\b"}
    for media, sel, decls in d.rules:
        for p, v in decls:
            if p in ("color", "fill", "background", "background-color"):
                cs = colors_in(resolve(v, d.vars))
                if not cs:
                    continue
                for k, pat in pats.items():
                    if k not in found and re.search(pat, sel):
                        found[k] = cs[0]
    if d.delta_color == "sentiment":
        want = {"good": d.palette["good"], "bad": d.palette["bad"]}
    elif d.delta_color == "direction":
        want = {"up": d.palette["up"], "down": d.palette["down"]}
    else:
        want = {}
    ok = all(k in found and dist(found[k], w) <= 10 for k, w in want.items())
    names = {"good": "好", "bad": "壞", "up": "漲", "down": "跌"}
    obs = "、".join(f"{names[k]} {hexs(found[k])}" for k in ("good", "bad", "up", "down") if k in found) or "未定義增減色"
    out.append(R("P3", "增減色", "pass" if ok else "fail", obs, cmp="observed"))

    # P4 依好壞上色：每個增減值要有極性宣告，class 要和「方向 × 極性」一致
    if d.delta_color != "sentiment":
        out.append(R("P4", "依好壞上色", "na", f"delta_color={d.delta_color}"))
    else:
        colour_cls = {"good", "bad", "neutral", "up", "down", "flat"}
        expect = {("higher-better", "up"): "good", ("higher-better", "down"): "bad",
                  ("lower-better", "up"): "bad", ("lower-better", "down"): "good",
                  ("market", "up"): "up", ("market", "down"): "down"}
        n = missing = wrong = 0
        bad_examples = []

        def polarity(node):
            for a in [node, *node.ancestors()]:
                if a.attrs.get("data-polarity"):
                    return a.attrs["data-polarity"]
            return None
        for node in d.root.iter():
            cls = node.classes() & colour_cls
            if not cls or any(a.tag == "svg" for a in node.ancestors()):
                continue
            txt = node.get_text().strip()
            if re.search(r"[▲△]|^[+＋]\s*\d", txt):
                direction = "up"
            elif re.search(r"[▼▽]|^[−\-–]\s*\d", txt):
                direction = "down"
            elif re.search(r"^[—–-]|(?<![\d.])0(\.0+)?\s*(%|個百分點)", txt):
                direction = "flat"
            else:
                continue
            n += 1
            pol = polarity(node)
            if pol not in ("higher-better", "lower-better", "neutral", "market"):
                missing += 1
                continue
            want_c = "neutral" if (pol == "neutral" or direction == "flat") else expect[(pol, direction)]
            if want_c not in cls and not (want_c == "neutral" and "flat" in cls):
                wrong += 1
                bad_examples.append(f"{txt[:12]}（{pol}）應為 .{want_c}")
        for fig in [x for x in d.root.iter() if x.tag == "figure"] or []:
            pol = fig.attrs.get("data-polarity")
            for el in fig.iter():
                c2 = el.classes()
                if c2 & {"s-up", "s-down"} and pol != "market":
                    wrong += 1
                    bad_examples.append("非行情圖用了 s-up／s-down")
                    break
                if c2 & {"s-good", "s-bad"} and not pol:
                    missing += 1
                    break
        if n:
            st = "pass" if not missing and not wrong else "fail"
            obs = f"增減值 {n} 個，未宣告極性 {missing}、上色不符 {wrong}"
        else:
            # 沒有上色的增減值：文字裡也找不到增減值才算不適用，找得到就是沒上色
            plain = [t for t in visible_text_nodes(d)
                     if not any(a.tag == "svg" for a in t.ancestors()) and DELTA_TEXT_RE.search(t.text)]
            if plain:
                st, obs = "fail", f"有 {len(plain)} 處增減值沒用好壞色標示"
                bad_examples += [DELTA_TEXT_RE.search(t.text).group(0).strip() for t in plain[:3]]
            elif missing or wrong:
                st, obs = "fail", f"圖的極性未宣告 {missing}、上色不符 {wrong}"
            else:
                st, obs = "na", "報表沒有增減值"
        out.append(R("P4", "依好壞上色", st, obs, "；".join(bad_examples[:3])))

    # ---- 文字類檢查共用
    tn_all = visible_text_nodes(d)
    tn_nosvg = [t for t in visible_text_nodes(d, ("svg",))]
    tn_body = [t for t in tn_nosvg if not_in_footer(t)]
    txt_all = "\n".join(t.text for t in tn_all)
    txt_body = "\n".join(t.text for t in tn_body)

    # ---- F 數字
    units, bad = [], []
    for u, pat, rule in P["money_units"]:
        if re.search(pat, txt_all):
            units.append(u)
            if rule is False or (rule == "finance" and d.reader != "finance"):
                bad.append(u)
    out.append(R("F1", "金額單位", "pass" if not bad else "fail", "＋".join(units) or "（無）",
                 ("不允許：" + "、".join(bad)) if bad else "", cmp="observed"))
    # 只檢查「算出來的指標」：KPI、表格裡的百分比，以及正文中緊跟在指標詞後面的百分比。
    # 「約 28%」「3% 以下」和方案參數（縮減 20%）不檢查。
    metric_words = P["metric_words"]
    dec, fw = {}, 0
    for t in tn_body:
        in_cell = any(a.tag == "td" or "kpi" in a.classes() for a in t.ancestors())
        for m in re.finditer(r"(\d+(?:\.(\d+))?)\s*([%％])", t.text):
            before, after = t.text[max(0, m.start() - 8):m.start()], t.text[m.end():m.end() + 2]
            after = t.text[m.end():m.end() + 4]
            before = t.text[max(0, m.start() - 16):m.start()]
            if re.search(P["approx_before"], before) or re.match(P["approx_after"], after):
                continue
            if not (in_cell or re.search(metric_words + P["metric_tail"], before)):
                continue
            fw += m.group(3) == "％"
            k = len(m.group(2)) if m.group(2) else 0
            dec[k] = dec.get(k, 0) + 1
    ok = fw == 0 and set(dec) <= {1}
    out.append(R("F2", "百分比一位小數", "pass" if ok else "fail",
                 "、".join(f"{k} 位小數 {v} 個" for k, v in sorted(dec.items())) + (f"、全形％ {fw} 個" if fw else "") or "（無指標百分比）"))
    nocomma = re.findall(r"(?<![\d.,/:\-#\w])\d{5,}(?![\d,])", txt_body)
    out.append(R("F3", "千分位", "pass" if not nocomma else "fail", f"缺千分位 {len(nocomma)} 處",
                 "、".join(nocomma[:5])))
    kpi_txt = "".join(n.get_text() for n in kpis)
    styles = set()
    if re.search(r"[▲▼△▽]", kpi_txt):
        styles.add("▲▼")
    # 只看「增減值」：帶 % 或「個百分點」的有號數字；負的水準值（例如 eNPS −9.3）不算
    if re.search(r"(?<![\d\w])[+＋−\-–]\s*\d[\d.,]*\s*(%|％|個百分點|pp)", kpi_txt):
        styles.add("+−")
    if not kpis:
        out.append(R("F4", "KPI 增減符號", "na", "無 KPI 卡"))
    else:
        out.append(R("F4", "KPI 增減符號", "pass" if styles == {"▲▼"} else "fail",
                     " 與 ".join(sorted(styles)) or "（無增減符號）", cmp="observed"))
    roc = len(re.findall(r"民國\s*\d{2,3}\s*年", txt_all))
    bare_roc = len(re.findall(r"(?<![\d民國])(?<!民國\s)1[01]\d\s*年", txt_all))
    greg = len(re.findall(r"20\d\d\s*年", txt_all)) + len(re.findall(r"20\d\d/\d", txt_all))
    kinds = [k for k, v in (("西元", greg), ("民國", roc), ("裸民國年", bare_roc)) if v]
    want = "西元" if d.year_style == "gregorian" else "民國"
    ok = kinds in ([want], []) if want == "西元" else kinds == ["民國"]
    out.append(R("F5", "年份格式", "pass" if ok else "fail", "＋".join(kinds) or "（無年份）", cmp="observed"))
    hits = [(label, re.findall(pat, txt_body)) for label, pat in P["date_forbid"]]
    out.append(R("F6", "日期格式", "pass" if not any(h for _, h in hits) else "fail",
                 "、".join(f"{label} {len(h)}" for label, h in hits),
                 "、".join(str(x) for _, h in hits for x in h[:3])))
    marks = []
    for k, pat in (("NT$", r"NT\$"), ("US$", r"US\$"), ("新台幣", r"新(台|臺)幣"), ("美元", r"美元"),
                   ("裸 $", r"(?<![A-Z])\$\s*\d")):
        if re.search(pat, txt_all):
            marks.append(k)
    out.append(R("F7", "幣別寫法", "pass" if "裸 $" not in marks else "fail", "＋".join(marks) or "（無前綴）",
                 cmp="observed"))

    # ---- Z 在地語言（只給中文預設）
    if P.get("locale") != "zh":
        for zid, zname in (("Z1", "全形標點"), ("Z2", "中英數間空格"), ("Z3", "無簡體字"), ("Z4", "台灣用詞")):
            out.append(R(zid, zname, "na", f"{P['id']} 不適用"))
    else:
        punct = 0
        for t in tn_all:
            punct += len(re.findall(f"[{CJK}][,;:?!()]|[,;:?!()][{CJK}]", t.text))
        quotes = len(re.findall(r"[“”‘’]", txt_all))
        out.append(R("Z1", "全形標點", "pass" if not punct and not quotes else "fail",
                     f"半形標點貼中文 {punct} 處、彎引號 {quotes} 處"))
        sp = nosp = 0
        for t in tn_all:
            s = t.text
            nosp += len(re.findall(f"[{CJK}][A-Za-z0-9]|[A-Za-z0-9][{CJK}]", s))
            sp += len(re.findall(f"[{CJK}] [A-Za-z0-9]|[A-Za-z0-9] [{CJK}]", s))
        ratio = sp / (sp + nosp) if (sp + nosp) else 1.0
        if P["cjk_latin_space"]:
            st = "pass" if ratio >= 0.9 else "fail"
        else:
            st = "pass" if ratio <= 0.1 else "fail"
        style = "有空格" if ratio >= 0.9 else ("無空格" if ratio <= 0.1 else "混用")
        out.append(R("Z2", "中英數間空格", st, style, f"有空格 {sp}／共 {sp + nosp} 處", cmp="observed"))
        simp = sorted({c for c in txt_all if c in P["simplified_chars"]})
        out.append(R("Z3", "無簡體字", "pass" if not simp else "fail", f"{len(simp)} 字" + (f"：{''.join(simp[:10])}" if simp else "")))
        terms = [k for k in P["mainland_terms"] if k in txt_all]
        out.append(R("Z4", "台灣用詞", "pass" if not terms else "fail", "、".join(terms) or "無對岸用詞",
                     "；".join(f"{k}→{P['mainland_terms'][k]}" for k in terms)))

    # ---- H 標題
    if len(h1s) != 1:
        out.append(R("H1", "h1 是結論句", "fail", f"h1 {len(h1s)} 個", cmp="observed"))
    else:
        core = re.sub(r"[。！？\s]+$", "", h1)
        probs = []
        hlen = len(h1) if P.get("locale") == "en" else char_len(h1)
        if hlen > P["h1_max_chars"]:
            probs.append(f"{hlen} 字")
        if P.get("locale") == "en":
            has_dir = any(re.search(r"\b" + re.escape(w), h1, re.I) for w in P["h1_direction_words"])
        else:
            has_dir = any(w in h1 for w in P["h1_direction_words"])
        if not (re.search(r"\d", h1) or has_dir):
            probs.append("沒有數字或方向詞")
        if any(core.lower().endswith(e.lower()) for e in P["h1_topic_endings"]):
            probs.append("主題句結尾")
        kind = "結論句" if not probs else ("主題句" if "主題句結尾" in probs or "沒有數字或方向詞" in probs else "過長")
        out.append(R("H1", "h1 是結論句", "pass" if not probs else "fail", kind, "；".join(probs) + f"｜{h1}",
                     cmp="observed"))
    long_h2 = [(re.sub(r"\s+", " ", n.get_text()).strip() if P.get("locale") == "en" else re.sub(r"\s+", "", n.get_text()))
               for n in d.root.iter() if n.tag == "h2"]
    long_h2 = [h for h in long_h2 if len(h) > P["h2_max_chars"]]
    out.append(R("H2", "h2 長度", "pass" if not long_h2 else "warn", f"過長 {len(long_h2)} 個", "、".join(long_h2[:3])))

    # ---- K KPI
    if d.doc_kind == "one-pager":
        lo, hi = (3, 3) if d.reader == "exec" else ((2, 4) if d.reader == "mobile" else (3, 5))
        out.append(R("K1", "KPI 數量", "pass" if lo <= n_kpi <= hi else "fail", f"{n_kpi} 張", cmp="observed"))
        withb = sum(1 for n in kpis if any(w.lower() in n.get_text().lower() for w in P["kpi_basis_words"]))
        out.append(R("K2", "KPI 有比較基準", "pass" if n_kpi and withb == n_kpi else "fail", f"{withb}/{n_kpi}"))
    else:
        out.append(R("K1", "KPI 數量", "na", "備忘錄不檢查"))
        out.append(R("K2", "KPI 有比較基準", "na", "備忘錄不檢查"))

    # ---- G 圖表
    canv = sum(1 for n in d.root.iter() if n.tag == "canvas")
    libs = [n.attrs.get("src", "") for n in d.root.iter() if n.tag == "script" and
            re.search(r"echarts|chart\.js|chartjs|d3|plotly|highcharts|vega", n.attrs.get("src", ""), re.I)]
    tech = ("SVG" if d.svgs else "") + (" canvas" if canv else "") + (" 外部圖表庫" if libs else "")
    out.append(R("G1", "內嵌 SVG 圖", "pass" if d.svgs and not canv and not libs else "fail",
                 tech.strip() or "（無圖）", cmp="observed"))
    figs = charts
    good = sum(1 for f in figs if any(c.tag == "figcaption" and any(w.lower() in c.get_text().lower() for w in P["unit_words"])
                                      for c in f.iter()))
    total = max(len(figs), len(d.svgs))
    out.append(R("G2", "figure＋圖說含單位", "pass" if figs and good == len(figs) else "fail",
                 f"{good}/{total}"))
    worst = 0
    for svg in d.svgs:
        cols = set()
        for n in svg.iter():
            cs = []
            for a in ("fill", "stroke"):
                if a in n.attrs:
                    cs += colors_in(resolve(n.attrs[a], d.vars))
            if n.attrs.get("style"):
                cs += colors_in(resolve(n.attrs["style"], d.vars))
            for cl in n.classes():
                cs += d.class_colors.get(cl, [])
            for c in cs:
                if neutral(c):
                    continue
                name = d.palette_name(c)
                if name in semantic or name in ("series", "series_2", "muted", "ink_2", "line", "neutral"):
                    continue
                cols.add("accent" if name in ("accent", "accent_soft") else hexs(c))
        worst = max(worst, len(cols))
    out.append(R("G3", "每圖最多一個強調色", "pass" if worst <= 1 else "fail", f"最多 {worst} 個"))

    def marks(fig, tags):
        return [n for n in fig.iter() if n.tag in tags and not any(a.tag in ("defs", "pattern") for a in n.ancestors())
                and not (n.classes() & {"grid", "axis", "sc-hatch-bg", "sc-hatch-line"})]

    # G6 直接標籤：有圖例就提醒
    legends = [f for f in figs if any("legend" in " ".join(n.classes()) for n in f.iter())]
    out.append(R("G6", "直接標籤、不用圖例", "pass" if not legends else "warn",
                 f"有圖例的圖 {len(legends)} 張" if legends else "沒有圖例"))
    # G7 無障礙：svg 有 role=img、title、desc；figure 附資料表
    probs = []
    for i, f in enumerate(figs, 1):
        svgs = [n for n in f.iter() if n.tag == "svg"]
        if not svgs:
            continue
        sv = svgs[0]
        kids = [c for c in sv.children if c.tag != "#text"]
        if sv.attrs.get("role") != "img":
            probs.append(f"圖 {i} 沒有 role=img")
        if not any(c.tag == "title" and c.get_text(skip=()).strip() for c in kids):
            probs.append(f"圖 {i} 沒有 title")
        if not any(c.tag == "desc" and c.get_text(skip=()).strip() for c in kids):
            probs.append(f"圖 {i} 沒有 desc")
        if not any(n.tag == "details" and "chart-data" in n.classes() and any(t.tag == "table" for t in n.iter())
                   for n in f.iter()):
            probs.append(f"圖 {i} 沒有資料表")
    if not figs:
        out.append(R("G7", "圖的文字說明與資料表", "na", "沒有圖"))
    else:
        ok_n = len(figs) - len({p_.split(" ")[1] for p_ in probs})
        out.append(R("G7", "圖的文字說明與資料表", "pass" if not probs else "fail", f"{ok_n}/{len(figs)} 張齊全",
                     "；".join(probs[:4])))
    # G8 折線最多 4 條、堆疊最多 4 段
    over = []
    for i, f in enumerate(figs, 1):
        kind = f.attrs.get("data-chart", "")
        if kind in ("line", "area"):
            n = len(marks(f, ("polyline", "path")))
        elif kind in ("stacked", "bar-stacked"):
            rects = marks(f, ("rect",))
            series = {r.attrs.get("data-series") for r in rects if r.attrs.get("data-series")}
            n = len(series) if series else len({" ".join(sorted(r.classes())) for r in rects})
        else:
            continue
        if n > 4:
            over.append(f"圖 {i}（{kind}）{n} 個系列")
    out.append(R("G8", "折線、堆疊最多 4 個系列", "pass" if not over else "fail", "；".join(over) or "都在 4 個以內"))
    # G9 一兩個數字不畫圖
    few = [i for i, f in enumerate(figs, 1) if f.attrs.get("data-chart", "") in ("bar", "bar-h")
           and len(marks(f, ("rect",))) <= 2]
    out.append(R("G9", "一兩個數字不畫圖", "pass" if not few else "warn",
                 f"只有 2 根以下長條的圖 {len(few)} 張" if few else "沒有"))
    # U1 情境記號
    sc_cls = {"prior": "sc-prior", "plan": "sc-plan", "forecast": "sc-forecast"}
    marked = [n for n in d.root.iter() if n.attrs.get("data-scenario")]
    bad = []
    for n in marked:
        v = n.attrs["data-scenario"]
        cls = n.classes()
        if v not in ("actual", "prior", "plan", "forecast"):
            bad.append(f"未知情境 {v}")
        elif v == "actual" and cls & set(sc_cls.values()):
            bad.append("實際值用了空心或斜線")
        elif v != "actual" and sc_cls[v] not in cls:
            bad.append(f"{v} 少了 .{sc_cls[v]}")
    if any(n.attrs.get("data-scenario") == "forecast" for n in marked) and \
            not any(n.tag == "pattern" and n.attrs.get("id") == "sc-hatch" for n in d.root.iter()):
        bad.append("缺 pattern#sc-hatch")
    hint_words = r"計畫|預算|目標|預測|(?i:\b(?:budget|plan|target|forecast)\b)"
    hinted = [f for f in figs if not any(n.attrs.get("data-scenario") for n in f.iter())
              and re.search(hint_words, "".join(c.get_text() for c in f.iter() if c.tag == "figcaption"))]
    if bad:
        out.append(R("U1", "情境記號", "fail", f"標記 {len(marked)} 個，錯 {len(bad)} 個", "；".join(bad[:4])))
    elif hinted:
        out.append(R("U1", "情境記號", "warn", f"{len(hinted)} 張圖說提到計畫或預測，但沒有情境記號"))
    elif marked:
        out.append(R("U1", "情境記號", "pass", f"標記 {len(marked)} 個"))
    else:
        out.append(R("U1", "情境記號", "na", "沒有比較情境"))

    return out



# ---------------------------------------------------------------- 雙語（B）與深色（D）
MONTHS = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
MONTH_RE = re.compile(r"\b(?:(Jan)(?:uary)?|(Feb)(?:ruary)?|(Mar)(?:ch)?|(Apr)(?:il)?|(May)(?=\s+\d)|(Jun)e?|(Jul)y?|"
                      r"(Aug)(?:ust)?|(Sep)(?:t|tember)?|(Oct)(?:ober)?|(Nov)(?:ember)?|(Dec)(?:ember)?)\b\.?")
TOKEN_KEYS = ["accent", "accent_soft", "good", "bad", "neutral", "up", "down", "ink", "ink_2", "muted",
              "series", "series_2", "line", "surface", "bg"]
TEXT_TOKENS = ["ink", "ink_2", "muted", "neutral", "accent", "good", "bad", "up", "down"]
BG_TOKENS = ["bg", "surface", "accent_soft"]


def number_keys(text, en):
    """抽出數字，轉成「有效數字」比對用的 key：單位（萬、億、K、M）只差 10 的次方，所以只比前 3 位有效數字。"""
    t = text
    if en:
        t = MONTH_RE.sub(lambda m: f" {MONTHS[next(g for g in m.groups() if g)]} ", t)
    else:
        t = re.sub(r"第([一二三四])季", lambda m: f" {'一二三四'.index(m.group(1)) + 1} ", t)
    keys = []
    for m in re.finditer(r"\d[\d,]*(?:\.\d+)?", t):
        raw = m.group(0).rstrip(",").replace(",", "")
        try:
            v = float(raw)
        except ValueError:
            continue
        if v == 0:
            keys.append(0.0)
            continue
        while v >= 10:
            v /= 10
        while v < 1:
            v *= 10
        keys.append(round(v, 2))
    return keys


def same_numbers(a, b):
    a, b = sorted(a), list(b)
    left = []
    for x in a:
        hit = next((i for i, y in enumerate(b) if abs(x - y) <= 0.011), None)
        if hit is None:
            left.append(x)
        else:
            b.pop(hit)
    return left, b


def lum(rgb):
    c = [x / 255 for x in rgb]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def css_name(key):
    return "--" + key.replace("_", "-")


def check_global(d, langs, presets, brand):
    """不分語言、主題的檢查：B1–B3 雙語，D1–D2 深色。d 是沒剪過語言的完整文件。"""
    out = []
    A = d.html.attrs
    multi = len(langs) >= 2
    pairs, orphans, wrong, unpaired = [], [], [], []
    if multi:
        p0, p1 = presets[langs[0]], presets[langs[1]]

        def which(n):
            v = n.attrs.get("lang")
            if not v or n.tag == "html":
                return None
            return 0 if lang_matches(v, p0) else (1 if lang_matches(v, p1) else None)

        def in_nav(n):
            return any(a.tag == "nav" for a in [n, *n.ancestors()])

        seen = set()
        for parent in d.root.iter():
            sib = [c for c in parent.children if c.tag != "#text" and which(c) is not None and not in_nav(c)]
            allsib = [c for c in parent.children if c.tag != "#text"]
            i = 0
            while i < len(sib):
                a = sib[i]
                b = sib[i + 1] if i + 1 < len(sib) else None
                adjacent = b is not None and allsib.index(b) == allsib.index(a) + 1
                if b is not None and adjacent and which(b) == 1 - which(a):
                    pairs.append((a, b) if which(a) == 0 else (b, a))
                    i += 2
                else:
                    orphans.append(a.get_text().strip()[:20] or f"<{a.tag}>")
                    i += 1
        for n in d.root.iter():
            k = which(n)
            if k is None or in_nav(n):
                continue
            txt = n.get_text()
            has_cjk = bool(CJK_RE.search(txt))
            side = p0 if k == 0 else p1
            if side.get("locale") == "zh" and re.search(r"[A-Za-z]", txt) and not has_cjk:
                wrong.append(f"{txt.strip()[:16]}（應為中文）")
            if side.get("locale") == "en" and has_cjk:
                wrong.append(f"{txt.strip()[:16]}（英文段落含中文）")
        for t in d.root.text_nodes(("style", "script", "title", "head")):
            if any(which(a) is not None for a in t.ancestors()):
                continue
            s = t.text.strip()
            if CJK_RE.search(s) or re.search(r"[a-z]{2,}", s):
                unpaired.append(s[:16])
        st = "pass" if pairs and not orphans and not wrong and not unpaired else "fail"
        obs = f"{len(pairs)} 組成對、單邊 {len(orphans)}、語言錯置 {len(wrong)}、未翻譯文字 {len(unpaired)}"
        out.append(R("B1", "雙語成對、沒有漏翻", st, obs, "；".join((orphans + wrong + unpaired)[:4])))
        mism = []
        for a, b in pairs:
            la, lb = same_numbers(number_keys(a.get_text(), p0.get("locale") == "en"),
                                  number_keys(b.get_text(), p1.get("locale") == "en"))
            if la or lb:
                mism.append(f"{a.get_text().strip()[:14]}｜{b.get_text().strip()[:14]}")
        out.append(R("B2", "兩種語言的數字一致", "pass" if pairs and not mism else "fail",
                     f"{len(pairs) - len(mism)}/{len(pairs)} 組數字相同", "；".join(mism[:4])))
        tog = {n.attrs.get("data-toggle") for n in d.root.iter() if n.attrs.get("data-toggle")}
        inline_js = any(n.tag == "script" and not n.attrs.get("src") and "data-lang" in n.get_text(skip=())
                        for n in d.root.iter())
        title_alt = all(A.get("data-title-" + presets[l]["lang"][0].split("-")[0]) for l in langs[1:])
        miss = [x for x, ok in (("語言切換鈕", "lang" in tog), ("切換用的內嵌 script", inline_js),
                                ("第二語言的 data-title", title_alt)) if not ok]
        out.append(R("B3", "語言切換", "pass" if not miss else "fail", "齊全" if not miss else "缺 " + "、".join(miss)))
    else:
        for bid, name in (("B1", "雙語成對、沒有漏翻"), ("B2", "兩種語言的數字一致"), ("B3", "語言切換")):
            out.append(R(bid, name, "na", "單一語言（選用的雙語沒有啟用）"))

    # D1 深色 token：兩個地方都要宣告（跟系統的 @media 與手動切換的 [data-theme="dark"]），值要等於預設
    P = presets[langs[0]]
    want = dict(P["colors_dark"])
    for k in ("accent", "accent_soft"):
        if brand.get(k + "_dark"):
            want[k] = brand[k + "_dark"]
    blocks = {"media": {}, "attr": {}}
    for media, sel, decls in d.rules:
        if "print" in media:
            continue
        if "prefers-color-scheme" in media and "dark" in media:
            tgt = blocks["media"]
        elif re.search(r"data-theme\s*=\s*['\"]?dark", sel):
            tgt = blocks["attr"]
        else:
            continue
        for p_, v in decls:
            if p_.startswith("--"):
                tgt[p_] = v
    probs = []
    if not blocks["media"] and not blocks["attr"]:
        out.append(R("D1", "深色主題 token", "na", "只有淺色（選用的深色沒有啟用）"))
    for where, vars_ in (blocks.items() if (blocks["media"] or blocks["attr"]) else []):
        if not vars_:
            probs.append("缺 " + ("prefers-color-scheme 深色區塊" if where == "media" else '[data-theme="dark"] 區塊'))
            continue
        missing = [css_name(k) for k in TOKEN_KEYS if css_name(k) not in vars_]
        off = [css_name(k) for k in TOKEN_KEYS if css_name(k) in vars_ and
               (to_rgb(resolve(vars_[css_name(k)], vars_)) is None or
                dist(to_rgb(resolve(vars_[css_name(k)], vars_)), to_rgb(want[k])) > 10)]
        if missing:
            probs.append(f"{where} 少 {len(missing)} 個 token")
        if off:
            probs.append(f"{where} 值不符：{', '.join(off[:4])}")
    if blocks["media"] or blocks["attr"]:
        cs = re.search(r"color-scheme\s*:\s*([^;}]*)", d.css_text)
        if not cs or "dark" not in cs.group(1):
            probs.append("沒宣告 color-scheme: light dark")
        out.append(R("D1", "深色主題 token", "pass" if not probs else "fail", "齊全" if not probs else "；".join(probs)))

    # D2 對比度：文字色對背景色都要 4.5:1 以上（WCAG AA），淺色、深色各算一次
    worst, fails = None, []
    for theme, vars_ in (("淺", d.light_vars), ("深", {**d.light_vars, **d.dark_vars})):
        if theme == "深" and not d.dark_vars:
            continue
        for fg in TEXT_TOKENS:
            for bg in BG_TOKENS:
                a = to_rgb(resolve(vars_.get(css_name(fg), ""), vars_) or "x")
                b = to_rgb(resolve(vars_.get(css_name(bg), ""), vars_) or "x")
                if a is None or b is None:
                    continue
                r = contrast(a, b)
                if worst is None or r < worst[0]:
                    worst = (r, f"{theme} {fg}/{bg}")
                if r < 4.5:
                    fails.append(f"{theme} {fg}/{bg} {r:.2f}")
    obs = f"最低 {worst[0]:.2f}（{worst[1]}）" if worst else "找不到顏色 token"
    out.append(R("D2", "文字對比度 ≥ 4.5", "pass" if worst and not fails else "fail", obs, "；".join(fails[:5])))
    return out


RANK = {"fail": 3, "warn": 2, "pass": 1, "na": 0}


def merge(combos):
    """combos: [(label, results)]，同一項取最差；觀察值不同時列出各組合。"""
    merged = []
    for i, r0 in enumerate(combos[0][1]):
        rs = [(lab, res[i]) for lab, res in combos]
        st = max((r["status"] for _, r in rs), key=RANK.get)
        obs_set = []
        for lab, r in rs:
            if r["observed"] not in [o for _, o in obs_set]:
                obs_set.append((lab, r["observed"]))
        obs = obs_set[0][1] if len(obs_set) == 1 else "｜".join(f"{lab}：{o}" for lab, o in obs_set)
        det = "｜".join(f"{lab}：{r['detail']}" for lab, r in rs if r["status"] == st and r["detail"])
        if len({r["detail"] for _, r in rs if r["status"] == st and r["detail"]}) == 1:
            det = next(r["detail"] for _, r in rs if r["status"] == st and r["detail"])
        merged.append(R(r0["id"], r0["name"], st, obs, det, cmp=r0["cmp"]))
    return merged


# ---------------------------------------------------------------- CLI
def load_preset(pid):
    return json.loads((PRESET_DIR / f"{pid}.json").read_text(encoding="utf-8"))


def run_one(path, args):
    brand = json.loads(Path(args.brand).read_text(encoding="utf-8")) if args.brand else {}
    probe = Doc(path, load_preset("zh-TW"), brand, args.doc, args.reader)
    langs = probe.html.attrs.get("data-langs", "").split() or [args.preset_given or probe.html.attrs.get("data-preset") or "zh-TW"]
    presets = {l: load_preset(l) for l in langs}
    primary = presets[langs[0]]
    execs = sorted({w for p in presets.values() for w in p.get("exec_audiences", [])})
    combos = []
    multi = len(langs) >= 2
    for l in langs:
        for theme in (("light", "dark") if probe.dark_vars else ("light",)):
            d = Doc(path, presets[l], brand, args.doc, args.reader, lang=l if multi else None, theme=theme,
                    font_stack=primary["font_stack"], exec_audiences=execs)
            label = f"{l}·{'淺' if theme == 'light' else '深'}"
            combos.append((label, check(d)))
    full = Doc(path, primary, brand, args.doc, args.reader)
    return probe, merge(combos) + check_global(full, langs, presets, brand)


ICON = {"pass": "✓", "fail": "✗", "warn": "!", "na": "–"}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    compare = bool(argv) and argv[0] == "compare"
    if compare:
        argv = argv[1:]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--doc", choices=["one-pager", "decision-memo"])
    ap.add_argument("--reader", choices=["exec", "manager", "mobile", "finance"])
    ap.add_argument("--preset", dest="preset_given", help="預設讀 html 的 data-preset，沒有就用 zh-TW")
    ap.add_argument("--brand")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if not compare:
        allres = {}
        rc = 0
        for f in args.files:
            d, res = run_one(f, args)
            allres[f] = res
            if any(r["status"] == "fail" for r in res):
                rc = 1
            if not args.json:
                n = {s: sum(1 for r in res if r["status"] == s) for s in ICON}
                print(f"\n{f}  [{d.doc_kind} / {d.reader}]  通過 {n['pass']}、未過 {n['fail']}、提醒 {n['warn']}")
                for r in res:
                    line = f"  {ICON[r['status']]} {r['id']:<3} {r['name']}：{r['observed']}"
                    if r["status"] != "pass" and r["detail"]:
                        line += f"  （{r['detail']}）"
                    print(line)
        if args.json:
            print(json.dumps(allres, ensure_ascii=False, indent=2))
        return rc

    runs = [(f, run_one(f, args)[1]) for f in args.files]
    ids = [r["id"] for r in runs[0][1]]
    table = []
    for i, cid in enumerate(ids):
        rs = [res[i] for _, res in runs]
        key = "observed" if rs[0]["cmp"] == "observed" else "status"
        vals = [r[key] for r in rs]
        table.append({"id": cid, "name": rs[0]["name"], "same": len(set(vals)) == 1,
                      "values": [f"{ICON[r['status']]} {r['observed']}" for r in rs]})
    diff = sum(1 for t in table if not t["same"])
    if args.json:
        print(json.dumps({"files": args.files, "checks": table, "differ": diff, "total": len(table)},
                         ensure_ascii=False, indent=2))
    else:
        print(f"{len(args.files)} 份檔案，{len(table)} 項檢查中 {diff} 項不一致")
        for t in table:
            print(f"  {'=' if t['same'] else '≠'} {t['id']:<3} {t['name']}：" + " ｜ ".join(t["values"]))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        sys.exit(0)
