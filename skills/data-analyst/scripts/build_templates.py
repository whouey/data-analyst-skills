"""產生範本：
- templates/*.html：預設範本（單一語言、淺色），由 templates/src/*.body.html 內嵌 tokens.css。
- templates/bilingual-dark/*.html：選用功能的範例（繁中＋英文切換、淺色＋深色），
  由 templates/src/bilingual/*.body.html 內嵌 tokens.css 與 options/ 裡的選用檔。
"""
from pathlib import Path

root = Path(__file__).resolve().parent.parent / "templates"
opt = root / "options"
tokens = (root / "tokens.css").read_text(encoding="utf-8").strip()
dark = (opt / "dark.css").read_text(encoding="utf-8").strip()
bilingual = (opt / "bilingual.css").read_text(encoding="utf-8").strip()
script = (opt / "toggle-script.html").read_text(encoding="utf-8").strip()
buttons = (opt / "toggle-buttons.html").read_text(encoding="utf-8").strip()

for src in sorted((root / "src").glob("*.body.html")):
    out = root / src.name.replace(".body", "")
    out.write_text(src.read_text(encoding="utf-8").replace("/*TOKENS*/", tokens), encoding="utf-8")
    print("wrote", out.relative_to(root))

(root / "bilingual-dark").mkdir(exist_ok=True)
for src in sorted((root / "src" / "bilingual").glob("*.body.html")):
    out = root / "bilingual-dark" / src.name.replace(".body", "")
    html = src.read_text(encoding="utf-8")
    html = html.replace("/*TOKENS*/", "\n".join([tokens, dark, bilingual]))
    html = html.replace("<!--TOGGLE-->", script).replace("<!--NAV-->", buttons)
    out.write_text(html, encoding="utf-8")
    print("wrote", out.relative_to(root))
