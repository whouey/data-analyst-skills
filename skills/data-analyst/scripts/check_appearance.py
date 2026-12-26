#!/usr/bin/env python3
"""報表外觀檢查器 v0：讀最終 HTML，逐條回報 reference/appearance.md 的規則。

不用 LLM、不開瀏覽器、只用標準函式庫，同一份檔案永遠得到同一個結果。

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
class Doc:
    def __init__(self, path, preset, brand, doc_kind=None, reader=None):
        self.path = Path(path)
        raw = self.path.read_text(encoding="utf-8", errors="replace")
        tb = TreeBuilder()
        tb.feed(raw)
        self.raw, self.root = raw, tb.root
        self.html = next((n for n in self.root.iter() if n.tag == "html"), self.root)
        self.preset = preset
        self.colors = dict(preset["colors"])
        for k in ("accent", "accent_soft"):
            if brand.get(k):
                self.colors[k] = brand[k]
        self.font_stack = brand.get("font_stack") or preset["font_stack"]
        self.year_style = brand.get("year_style") or preset["year_style"]
        self.delta_color = brand.get("delta_color") or preset["delta_color"]
        self.doc_kind = doc_kind or self.html.attrs.get("data-doc") or "one-pager"
        self.reader = reader or self.html.attrs.get("data-reader") or "manager"

        styles = [n.get_text(skip=()) for n in self.root.iter() if n.tag == "style"]
        self.css_text = "\n".join(styles)
        self.rules = parse_css(self.css_text)
        self.vars = {}
        for media, sel, decls in self.rules:
            if not media:
                for p, v in decls:
                    if p.startswith("--"):
                        self.vars[p] = v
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

    # 用到的顏色（只算「使用」，不算自訂屬性的定義）
    def used_colors(self):
        used = []
        for media, sel, decls in self.rules:
            if sel.startswith("@"):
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
    execs = P.get("exec_audiences", [])
    is_top = any(w in aud for w in execs) and not re.search(r"副總(?!裁)|特助|秘書", aud)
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
    labels = ["資料來源", "資料期間", "產出日期", "口徑"]
    ftext = "".join(n.get_text() for n in notes)
    found = [l for l in labels if l in ftext]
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
    tables = [n for n in d.root.iter() if n.tag == "table"]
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
    for t in visible_text_nodes(d, ("table", "svg", "figure", "footer", "figcaption")):
        main_nodes.append(t.text)
    body = " ".join(main_nodes)
    words = len(CJK_RE.findall(body)) + len(re.findall(r"[A-Za-z]+|\d[\d,.]*", body))
    limit = P["word_limits"]["exec_one-pager"] if (d.reader == "exec" and d.doc_kind == "one-pager") \
        else P["word_limits"][d.doc_kind]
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
        st = "pass" if n and not missing and not wrong else "fail"
        obs = f"增減值 {n} 個，未宣告極性 {missing}、上色不符 {wrong}" if n else "沒有用好壞色標示的增減值"
        out.append(R("P4", "依好壞上色", st, obs, "；".join(bad_examples[:3])))

    # ---- 文字類檢查共用
    tn_all = visible_text_nodes(d)
    tn_nosvg = [t for t in visible_text_nodes(d, ("svg",))]
    tn_body = [t for t in tn_nosvg if not_in_footer(t)]
    txt_all = "\n".join(t.text for t in tn_all)
    txt_body = "\n".join(t.text for t in tn_body)

    # ---- F 數字
    units = []
    for u, pat in [("億", r"億"), ("萬", r"萬元|\d\s*萬"), ("百萬", r"百萬"), ("千萬", r"千萬"), ("千元", r"千元"),
                   ("M/K/B", r"\d(?:\.\d+)?[MKB](?![A-Za-z])"), ("million/billion", r"(?i)\b(million|billion|bn)\b")]:
        if re.search(pat, txt_all):
            units.append(u)
    bad = [u for u in units if u in ("百萬", "千萬", "M/K/B", "million/billion")]
    if "千元" in units and d.reader != "finance":
        bad.append("千元")
    out.append(R("F1", "金額單位", "pass" if not bad else "fail", "＋".join(units) or "（無）",
                 ("不允許：" + "、".join(bad)) if bad else "", cmp="observed"))
    # 只檢查「算出來的指標」：KPI、表格裡的百分比，以及正文中緊跟在指標詞後面的百分比。
    # 「約 28%」「3% 以下」和方案參數（縮減 20%）不檢查。
    metric_words = r"(年增|年減|月增|月減|季增|季減|成長|下滑|衰退|增加|減少|占|佔|比重|率|達成|毛利)"
    dec, fw = {}, 0
    for t in tn_body:
        in_cell = any(a.tag == "td" or "kpi" in a.classes() for a in t.ancestors())
        for m in re.finditer(r"(\d+(?:\.(\d+))?)\s*([%％])", t.text):
            before, after = t.text[max(0, m.start() - 8):m.start()], t.text[m.end():m.end() + 2]
            after = t.text[m.end():m.end() + 4]
            if re.search(r"(約|近|逾|超過|不到)\s*$", before) or re.match(r"\s*(以上|以下|以內)", after):
                continue
            if not (in_cell or re.search(metric_words + r"[^，。；\d]{0,5}$", before)):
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
    iso = re.findall(r"\b20\d\d-\d\d(?:-\d\d)?\b", txt_body)
    us = re.findall(r"\b\d{1,2}/\d{1,2}/20\d\d\b", txt_body)
    en = re.findall(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\b", txt_body)
    out.append(R("F6", "日期格式", "pass" if not (iso or us or en) else "fail",
                 f"ISO {len(iso)}、美式 {len(us)}、英文月份 {len(en)}", "、".join((iso + us)[:5])))
    marks = []
    for k, pat in (("NT$", r"NT\$"), ("US$", r"US\$"), ("新台幣", r"新(台|臺)幣"), ("美元", r"美元"),
                   ("裸 $", r"(?<![A-Z])\$\s*\d")):
        if re.search(pat, txt_all):
            marks.append(k)
    out.append(R("F7", "幣別寫法", "pass" if "裸 $" not in marks else "fail", "＋".join(marks) or "（無前綴）",
                 cmp="observed"))

    # ---- Z 在地語言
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
        if char_len(h1) > P["h1_max_chars"]:
            probs.append(f"{char_len(h1)} 字")
        if not (re.search(r"\d", h1) or any(w in h1 for w in P["h1_direction_words"])):
            probs.append("沒有數字或方向詞")
        if any(core.endswith(e) for e in P["h1_topic_endings"]):
            probs.append("主題句結尾")
        kind = "結論句" if not probs else ("主題句" if "主題句結尾" in probs or "沒有數字或方向詞" in probs else "過長")
        out.append(R("H1", "h1 是結論句", "pass" if not probs else "fail", kind, "；".join(probs) + f"｜{h1}",
                     cmp="observed"))
    long_h2 = [re.sub(r"\s+", "", n.get_text()) for n in d.root.iter() if n.tag == "h2"]
    long_h2 = [h for h in long_h2 if len(h) > P["h2_max_chars"]]
    out.append(R("H2", "h2 長度", "pass" if not long_h2 else "warn", f"過長 {len(long_h2)} 個", "、".join(long_h2[:3])))

    # ---- K KPI
    if d.doc_kind == "one-pager":
        lo, hi = (3, 3) if d.reader == "exec" else ((2, 4) if d.reader == "mobile" else (3, 5))
        out.append(R("K1", "KPI 數量", "pass" if lo <= n_kpi <= hi else "fail", f"{n_kpi} 張", cmp="observed"))
        withb = sum(1 for n in kpis if any(w in n.get_text() for w in P["kpi_basis_words"]))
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
    good = sum(1 for f in figs if any(c.tag == "figcaption" and "單位" in c.get_text() for c in f.iter()))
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

    return out


# ---------------------------------------------------------------- CLI
def load_preset(pid):
    return json.loads((PRESET_DIR / f"{pid}.json").read_text(encoding="utf-8"))


def run_one(path, args):
    preset = load_preset(args.preset)
    brand = json.loads(Path(args.brand).read_text(encoding="utf-8")) if args.brand else {}
    d = Doc(path, preset, brand, args.doc, args.reader)
    return d, check(d)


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
    ap.add_argument("--preset", default="zh-TW")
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
