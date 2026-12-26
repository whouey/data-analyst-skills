"""把 tokens.css、切換鈕與切換 script 內嵌進 templates/src/*.body.html，產出 templates/*.html。"""
from pathlib import Path

root = Path(__file__).resolve().parent.parent / "templates"
tokens = (root / "tokens.css").read_text(encoding="utf-8")
toggle = (root / "src" / "_toggle.html").read_text(encoding="utf-8").strip()
nav = (root / "src" / "_nav.html").read_text(encoding="utf-8").strip()
for src in sorted((root / "src").glob("*.body.html")):
    out = root / src.name.replace(".body", "")
    html = src.read_text(encoding="utf-8")
    html = html.replace("/*TOKENS*/", tokens.strip()).replace("<!--TOGGLE-->", toggle).replace("<!--NAV-->", nav)
    out.write_text(html, encoding="utf-8")
    print("wrote", out.name)
