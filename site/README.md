# 展示頁（GitHub Pages）

純靜態 HTML/CSS/JS，沒有建置步驟：把整個 `site/` 資料夾當成 Pages 的根目錄就能用。

- `index.html`：首頁，標題數字、四個情境、授權表、測法與限制
- `s/<情境>.html`：前後對照頁，可切換「不裝規範／裝規範」「第 1 次／第 2 次」，或並排看；每份都附檢查器分數和未過的規則
- `examples/<情境>/<組>-<次>.html`：agent 原始輸出，未修改
- `assets/site.css`：沿用 `skills/data-analyst/templates/tokens.css` 的 token（含深色）
- `assets/theme.js`：中英文與深淺色切換，選擇存在瀏覽器裡，和報表共用；切換時也會同步 iframe 裡裝規範的報表
- `.nojekyll`：讓 Pages 不經 Jekyll 處理

## 部署

repo 已附 `.github/workflows/pages.yml`：`main` 分支的 `site/` 有變動時，用 GitHub Actions 把 `site/` 發布成 Pages。第一次要在 repo 的 Settings → Pages → Build and deployment → Source 選「GitHub Actions」，之後就會自動部署（也可以在 Actions 分頁手動執行）。

## 重新產生

範例或檢查器有變動時：

```sh
python3 examples/public-datasets/summarize.py examples/public-datasets   # 重算 summary.json（需先跑過檢查器）
python3 site/build_site.py
```
