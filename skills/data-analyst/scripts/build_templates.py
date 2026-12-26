"""把 templates/tokens.css 內嵌進 templates/src/*.body.html，產出 templates/*.html。"""
from pathlib import Path

root = Path(__file__).resolve().parent.parent / "templates"
tokens = (root / "tokens.css").read_text(encoding="utf-8")
for src in sorted((root / "src").glob("*.body.html")):
    out = root / src.name.replace(".body", "")
    out.write_text(src.read_text(encoding="utf-8").replace("/*TOKENS*/", tokens.strip()), encoding="utf-8")
    print("wrote", out.name)
