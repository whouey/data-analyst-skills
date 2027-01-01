# 報表外觀規範 v0.2

適用：一頁式摘要（`one-pager`）與決策備忘錄（`decision-memo`）兩種單檔 HTML。
目的：同一份資料、同一個問題，不論跑幾次，產出的長相都一樣，而且每一條都能用 `scripts/check_appearance.py` 自動檢查。

規則分兩級：**必須**（檢查器判 fail）和**建議**（判 warn）。每條規則有編號，檢查器回報同一個編號。

報表預設是單一語言（繁中或英文，`data-preset` 選 `zh-TW` 或 `en-US`）、淺色。v0.2 另有兩個**選用功能**，只在使用者要求時才加：同一份報表放繁中與英文、用按鈕切換（第 13 節），以及跟著系統的深色主題（第 14 節）。報表用了哪個功能，檢查器就對每種語言、每種主題各跑一次所有規則，每項取最差的結果；沒用的功能，相關檢查標為不適用。

## 0. 怎麼用

1. 決定四個參數，寫在 `<html>` 上：

   ```html
   <html lang="zh-Hant-TW" data-doc="one-pager" data-preset="zh-TW" data-reader="exec">
   ```

   | 參數 | 值 | 預設 |
   |---|---|---|
   | `data-doc` | `one-pager`、`decision-memo` | 必填 |
   | `data-preset` | `zh-TW`、`en-US`（`lang` 對應 `zh-Hant-TW`、`en-US`） | `zh-TW` |
   | `data-langs`、`data-title-en` | 只有選用的雙語才需要（見第 13 節） | 無 |
   | `data-reader` | `exec`、`manager`、`mobile`、`finance`（見第 10 節） | `manager` |
   | 讀者 | `<meta name="audience" content="人資長">`，寫實際的職稱；雙語時每種語言一個，各帶 `lang` | 必填 |
   | 品牌檔 | `brand.json`（見第 11 節） | 無 |

2. 從 `templates/one-pager.html` 或 `templates/decision-memo.html` 開始寫，不要從空白頁開始。範本已經內嵌 `tokens.css`，只換內容，不改 CSS。
3. 語言與在地格式：中文照 `reference/presets/zh-TW.md`，英文照 `reference/presets/en-US.md`。
4. 交付前跑 `python3 scripts/check_appearance.py output.html`，fail 全部修掉；warn 可以保留，但要在注意事項說明理由。最多改三輪。

## 1. 文件骨架（M）

- **M1 必須**：`<html lang>` 與 preset 一致（zh-TW 用 `zh-Hant-TW`）。
- **M2 必須**：有 `<meta name="viewport" content="width=device-width, initial-scale=1">` 和 `<title>`；`<title>` 與 h1 相同。
- **M3 必須**：`<html>` 上有 `data-doc`、`data-preset`、`data-reader`。
- **M4 必須**：單一檔案，不載外部 CSS、字型或 JS（無網路也要能開、能印）。
- **M6 必須**：`<head>` 裡有 `<meta name="audience">`，寫讀者職稱；`data-reader` 要和職稱相符（見第 10 節）：董事長、執行長這一級才用 `exec`，其他主管用 `manager`。
- **M5 必須**：頁尾 `<footer class="notes">` 依序寫：資料來源、資料期間、產出日期、口徑說明（指標定義、排除項目），需要時加「註 1」「註 2」對應正文的上標。

## 2. 版面順序與數量（L）

每個區塊用 `<section data-role="…">` 標示，檢查器依此判斷順序。

**一頁式摘要**（順序固定）：

| 順序 | data-role | 內容 | 數量 |
|---|---|---|---|
| 1 | （h1 + `p.lede`） | 結論句標題，下面 1 到 2 句補充 | 1 |
| 2 | `kpis` | KPI 卡 | 3 到 5 張（exec 固定 3 張） |
| 3 | `charts` | 圖 | 1 到 3 張 |
| 4 | `table` | 明細表（可省略） | 0 到 1 張，最多 8 列 |
| 5 | `caveats` | 注意事項 | 0 到 3 點 |
| 6 | `actions` | 下一步 | 1 到 3 點，每點有動詞、負責角色、時間 |

**決策備忘錄**（順序固定）：

| 順序 | data-role | 內容 |
|---|---|---|
| 1 | （h1 + `p.lede`） | h1 就是建議（BLUF），例如「建議採方案 B：……」 |
| 2 | `decision` | 一句決策請求：誰、在什麼日期前、核准什麼 |
| 3 | `context` | 背景（SCQA），最多 3 段 |
| 4 | `options` | 方案比較表，2 到 3 個方案，建議方案那一欄用 `class="recommended"` |
| 5 | `evidence` | 證據，每段一張圖或一個數字，最多 4 張圖 |
| 6 | `risks` | 風險與反證，至少 1 點 |
| 7 | `actions` | 核准後的下一步 |

- **L1 必須**：data-role 順序符合上表。
- **L2 必須**：數量在上表範圍內。
- **L3 必須**：一頁式摘要正文 600 字以內（exec 350 字）；決策備忘錄 1,200 字以內。字數算 CJK 字元加英數詞，不含表格、圖和頁尾。

## 3. 格線與間距

- 版心寬度：一頁式摘要 960px，決策備忘錄 760px（約一行 40 個中文字），置中。
- 間距只用 4、8、12、16、24、32、48 px（`--sp-1` 到 `--sp-7`）。
- 一頁式摘要的 KPI 用 12 欄格線：3 張各佔 4 欄、4 張各佔 3 欄、5 張用 `repeat(5, 1fr)`。
- 圖兩張以上時並排，各佔一半；三張時第一張滿寬。

## 4. 字體與字級（Y）

- **Y1 必須**：字體堆疊用 preset 指定的值（zh-TW 見 preset），只宣告一次在 `body`。
- **Y2 必須**：正文行高至少 1.6（中文 1.75），標題 1.35。
- **Y3 必須**：字級只用這 6 級：

  | token | 用途 | px |
  |---|---|---|
  | `--fs-kpi` | KPI 數值 | 30 |
  | `--fs-h1` | h1 | 26 |
  | `--fs-h2` | h2、決策請求 | 18 |
  | `--fs-body` | 正文、表格 | 15 |
  | `--fs-small` | 說明、圖說、KPI 標籤 | 13 |
  | `--fs-tiny` | 頁尾、軸標籤 | 12 |

- **Y4 必須**：中文不用斜體（`<i>`、`<em>`、`font-style: italic` 都不用）；強調用粗體或強調色。
- **Y5 必須**：數字用 `font-variant-numeric: tabular-nums`，表格數字靠右。

## 5. 顏色（P）

只有一個強調色，其餘是灰階和兩個好壞色。所有顏色都從 `tokens.css` 的變數取，不寫死色碼。

| token | 預設值 | 用途 |
|---|---|---|
| `--accent` | `#1F4E79` | 強調色：結論提到的系列、建議方案、決策請求框的邊線 |
| `--accent-soft` | `#E8EEF5` | 強調色的底色 |
| `--good` / `--bad` / `--neutral` | `#277230` `#C8102E` `#646C7B` | 增減對生意是好是壞（第 5.1 節） |
| `--up` / `--down` | 依 preset | 只給股價、匯率這類行情圖（zh-TW 紅漲綠跌） |
| `--ink` `--ink-2` `--muted` | `#1A1D23` `#4A5160` `#646C7B` | 文字三階 |
| `--series` `--series-2` | `#B8C0CC` `#D5DAE1` | 圖表非強調系列 |
| `--line` `--surface` `--bg` | `#E3E6EB` `#F6F7F9` `#FFFFFF` | 線、底、背景 |

- **P1 必須**：CSS 與 SVG 裡的每個顏色都在上表，或是純灰（RGB 三值相差 12 以內）。
- **P2 必須**：強調色等於 `--accent`（或品牌檔的值），全文件只有這一個非灰、非好壞色的顏色。
- **P3 必須**：增減用 `.good`、`.bad`、`.neutral` 三個 class 上色，顏色等於上表。

### 5.1 依好壞上色（P4）

顏色說的是「這個變化對生意是好是壞」，不是數字變大還是變小；漲跌方向交給 ▲▼ 符號。

1. 每個帶增減的指標都要宣告**極性**，寫在 KPI 卡、表格列或圖的 `figure` 上：
   - `data-polarity="higher-better"`：越高越好，例如營收、毛利、eNPS、準時率
   - `data-polarity="lower-better"`：越低越好，例如成本、流失率、客訴、延遲件數
   - `data-polarity="neutral"`：沒有好壞，例如人數、占比的變化，一律用 `.neutral`
   - `data-polarity="market"`：股價、匯率、指數這類行情，才用 `.up`／`.down`（zh-TW 紅漲綠跌）
2. 上色規則：`higher-better` 上升是 `.good`、下降是 `.bad`；`lower-better` 反過來；持平用 `.neutral`。
3. 圖表的增減長條用 `s-good`／`s-bad`（行情圖才用 `s-up`／`s-down`），所在的 `figure` 也要宣告極性。

- **P4 必須**：每個增減值都找得到極性宣告，而且 class 和「方向 × 極性」一致；非行情的圖不用 `s-up`／`s-down`。報表完全沒有增減值時，這條不適用；文字裡有 ▲▼ 或帶正負號的百分比、百分點，卻沒有上色，算不通過。

## 6. 數字（F）

一般規則（各 preset 再細化單位與符號）：

- **F1 必須**：同一份文件的金額只用 preset 允許的單位；同一張表、同一張圖只用一種單位，並寫在表頭或圖說（「單位：億元」）。
- **F2 必須**：百分比一律一位小數（13.4%）；百分比之間的差用「個百分點」。
- **F3 必須**：一萬以上的整數用千分位（12,345）；年份不加。
- **F4 必須**：增減在 KPI 與表格用符號（`+2.7%`、`−1.5%` 或 ▲▼，依 preset），在正文用文字（年增 2.7%、年減 1.5%）。
- 有效位數：KPI 數值 3 位有效數字（3.94 億元）；正文同一數字和 KPI 寫法一致。

## 7. 標題（H）

- **H1 必須**：全文件只有一個 h1，是一句結論，不是主題。zh-TW 30 字以內，含數字或方向詞（成長、下滑、持平、建議……），不能以「摘要、報告、分析、概況、簡報」結尾。
- **H2 建議**：每個 h2 也是結論句（行動標題），24 字以內。只讀 h1 和 h2 就能串成完整論點。
- 不用表情符號、不用全大寫英文、不加「重點一：」這類編號前綴。

## 8. KPI 卡（K）

```html
<div class="kpi" data-polarity="higher-better">
  <div class="kpi-label">11 月營收</div>
  <div class="kpi-value">3.94<span class="kpi-unit">億元</span></div>
  <div class="kpi-delta good">▲ 2.7% <span class="kpi-basis">年增</span></div>
</div>
```

- **K1 必須**：數量 3 到 5 張（exec 固定 3 張），一列排完。
- **K2 必須**：每張都有比較基準（年增、月增、較預算、較目標、達成率），不能只有數字。
- 標籤 10 字以內；單位放在數值後、字級小一級；比較基準寫在增減值後面。

## 9. 圖表（G）

- **G1 必須**：圖是內嵌 `<svg>`（可由 ECharts 伺服器端算繪成 SVG 後貼入），不用 `<canvas>`、不載 CDN 圖表庫。
- **G2 必須**：每張圖包在 `<figure class="chart" data-chart="bar|line|bar-h|stacked|waterfall|dot|small-multiples">` 裡，有 `<figcaption>`：第一行是結論句，第二行 `<span class="unit">單位：…；資料期間：…</span>`。
- **G3 必須**：每張圖最多一個強調系列，用 `--accent`；其他系列用 `--series`、`--series-2`。增減的長條可以改用好壞色（`s-good`／`s-bad`），此時不再用強調色。
- **G4 必須**：長條圖數值軸從 0 開始；折線不從 0 時，軸上第一個刻度旁標「≈」並在圖說註明。
- **G5 建議**：不用圓餅、3D、雙軸；類別超過 7 個時排序並合併為「其他」。
- **G6 建議**：系列名稱直接標在線尾或長條旁，不用圖例。真的需要圖例時放在圖的上方，順序和圖裡一樣。（出處：英國政府分析職能圖表指南、Urban Institute 風格指南，重述）
- **G7 必須**：每張圖都要讓看不到圖的人也讀得到：`<svg role="img">` 裡有 `<title>`（圖在說什麼）和 `<desc>`（一句話講出重點與關鍵數字），而且同一個 `figure` 裡附一份 `<details class="chart-data">` 資料表，列出圖上的數字。這份資料表不算進 L2 的表格數量。（出處：ONS 服務手冊，依 OGL v3.0 改寫；英國政府分析職能圖表指南，重述）

  ```html
  <svg viewBox="0 0 440 220" role="img">
    <title>各季營收年增率</title>
    <desc>年增率從 2025 Q4 的 6.1% 連續 4 季上升到 2026 Q3 的 12.4%。</desc>
    …
  </svg>
  <details class="chart-data"><summary>圖表資料</summary>
    <table>…</table>
  </details>
  ```

- **G8 必須**：折線圖最多 4 條線、堆疊圖最多 4 段。超過時只畫結論提到的那幾條，其餘併成「其他」，或改成每格一條的小倍數圖（`data-chart="small-multiples"`）。堆疊的每一段用 `data-series` 標名稱。（出處：英國政府分析職能圖表指南；Tufte、Schwabish 的小倍數，重述）
- **G9 建議**：只有一兩個數字要比時不畫圖，直接寫成大字（KPI 卡或正文）。長條圖只有 2 根以下時，檢查器提醒。（出處：Cole Nussbaumer Knaflic《Storytelling with Data》，重述）
- 樣式：格線只留水平線，`--line`、1px；軸標籤 `--muted`、12px；直接在線尾或長條上標數值；長條間距是長條寬度的一半。

## 10. 讀者情境（data-reader）

| 值 | 誰 | 調整 |
|---|---|---|
| `exec` | 只有董事長、執行長這一級：董事長、副董事長、董事會、執行長、總經理、CEO | KPI 固定 3 張；一頁式摘要 350 字以內；不出現技術詞（SQL、欄位名）；明細表省略 |
| `manager` | 其他所有主管（預設），包括副總、營運長、財務長、人資長、部門主管 | 照一般規則 |
| `mobile` | 在手機上看 | 版心 420px；KPI 兩欄；圖最多 2 張且全寬；表格最多 4 欄 |
| `finance` | 財會、稽核 | 表格可用千元單位（依 preset）；負數用括號；差異欄標「有利／不利」；百分比可兩位小數 |

## 11. 品牌與公司覆寫

公司或個人在 `brand.json` 覆寫 token，優先順序：preset ＜ brand.json ＜ 單份文件的 `data-*` 參數。

```json
{
  "name": "Acme 公司",
  "accent": "#0B6E4F",
  "accent_soft": "#E6F2EE",
  "font_stack": "\"Noto Sans TC\", \"PingFang TC\", \"Microsoft JhengHei\", sans-serif",
  "delta_color": "sentiment",
  "year_style": "gregorian",
  "logo_text": "ACME"
}
```

- 深色主題的強調色另用 `accent_dark`、`accent_soft_dark` 兩個鍵（寫進 `/* brand-dark */` 兩處），沒給就用預設的深色值。
- 只能覆寫上面這些鍵；`delta_color` 預設 `sentiment`（依好壞，好綠壞紅），也可設 `direction`（不看好壞，一律紅漲綠跌）或 `neutral`（增減全用 `--ink-2`，只靠 ▲▼）。
- agent 把品牌值寫進範本 `:root` 最後一段 `/* brand */`，不改其他 CSS。
- 檢查器用 `--brand brand.json` 讀同一份檔案。

## 12. 列印與手機（R）

- **R1 必須**：`@page { size: A4 portrait; margin: 14mm; }`；一頁式摘要印出來是一頁 A4 直式。
- **R2 必須**：`@media print` 拿掉陰影與背景色、`figure`、`.kpi`、`tr` 不跨頁斷開。
- **R3 必須**：`@media (max-width: 600px)` KPI 改兩欄、圖改全寬、表格外包 `.table-wrap` 可橫向捲動。

## 13. 選用：雙語（B）

使用者要求時才加；範例見 `templates/bilingual-dark/`，CSS 與切換鈕在 `templates/options/`。同一份檔案放繁中和英文兩個版本，數字、圖形、版面共用；讀者按右上角的按鈕切換，選擇會記住。沒選過時跟瀏覽器語言，關掉 JavaScript 時顯示主要語言。

- 每一段讀者看得到的文字都寫兩次，用 `lang` 標記並排，中文在前：

  ```html
  <h2><span lang="zh-Hant-TW">行動 App 成長最快</span><span lang="en">The mobile app grew fastest</span></h2>
  <div class="kpi-delta good">▲ 12.4%<span class="kpi-basis" lang="zh-Hant-TW">年增</span><span class="kpi-basis" lang="en">YoY</span></div>
  <text x="112" y="49" lang="zh-Hant-TW">新客</text><text x="112" y="49" lang="en">New</text>
  ```

- 沒有字的東西（純數字、%、▲▼、`2026 Q3`）只寫一次，放在成對的元素外面。
- 單位不同時，數值跟著單位一起寫兩次：`1.86 億元` 對 `NT$186M`、`9,860`（萬元）對 `98.6`（NT$M）。
- 英文版照 `presets/en-US.md`；中文版照 `presets/zh-TW.md`。兩種語言各自要符合所有規則（字數、標題、單位、日期）。
- 貼上 `options/bilingual.css`、`options/toggle-script.html` 與 `options/toggle-buttons.html`（沒加深色時拿掉主題鈕）。

- **B1 必須**：每個帶 `lang` 的元素都有另一種語言的元素緊鄰成對；成對元素外面沒有文字；中文那半有中文字，英文那半沒有中文字。
- **B2 必須**：每一對裡的數字一致。檢查器比前 3 位有效數字，所以單位換算（萬、億、K、M）不算不一致；月份英文名稱會換成數字比對。英文版裡，中文寫成數字的地方也要寫數字（`4 quarters`，不寫 `four quarters`）。
- **B3 必須**：有語言切換鈕、切換用的內嵌 script，以及 `data-title-en`。
- 沒有 `data-langs` 兩種語言時，B1–B3 不適用。

## 14. 選用：深色（D）

- 使用者要求時才加：把 `templates/options/dark.css` 貼在 tokens 後面，值不要改。想讓讀者手動切換時，再加切換 script 與主題鈕。
- 預設跟系統（`prefers-color-scheme`）；讀者也能用按鈕手動切換，選擇會記住。列印一律用淺色。
- 深色只換 token 值，不改版面；好壞色、強調色的用法完全一樣。

| token | 深色值 |
|---|---|
| `--bg` `--surface` `--line` | `#16191E` `#1E2229` `#2D333C` |
| `--ink` `--ink-2` `--muted` | `#E8EBF0` `#B6BDC9` `#8E97A7` |
| `--accent` `--accent-soft` | `#7DB3E8` `#1D2D3F` |
| `--good` `--bad` `--neutral` | `#5CBF62` `#FF7373` `#8E97A7` |
| `--up` `--down` | `#FF7373` `#5CBF62` |
| `--series` `--series-2` | `#566070` `#3C4350` |

- **D1 必須**：`@media (prefers-color-scheme: dark)` 和 `:root[data-theme="dark"]` 兩處都宣告全部 15 個顏色 token，值等於上表（品牌檔可用 `accent_dark`、`accent_soft_dark` 覆寫強調色）；`:root` 宣告 `color-scheme: light dark`。
- 沒有深色 token 時，D1 不適用。
- **D2 必須**：淺色（有深色時也算深色）裡，文字色（ink、ink-2、muted、neutral、accent、good、bad、up、down）對背景色（bg、surface、accent-soft）的對比度都至少 4.5:1（WCAG AA）。v0.2 因此把淺色的 muted、neutral 從 `#8A93A3` 調深到 `#646C7B`，good 從 `#2E7D32` 調深到 `#277230`。

## 15. 情境記號（U）

比較實際和去年、計畫或預測時，用固定的填色與外框區分「這是哪一種數字」，不用額外的顏色，所以不會和強調色、好壞色衝突。改寫自 IBCS® 標準 2.0 的 UNIFY 規則（© IBCS Association，CC BY-SA 4.0）。

| `data-scenario` | 意思 | 長相 | class |
|---|---|---|---|
| `actual` | 實際 | 實心（照 G3 用 `s-base`、`s-key` 或好壞色） | 不用另加 |
| `prior` | 去年或前期 | 淺色實心 | `sc-prior` |
| `plan` | 計畫、預算、目標 | 空心外框 | `sc-plan` |
| `forecast` | 預測 | 斜線 | `sc-forecast`（圖裡要有 `<pattern id="sc-hatch">`，範本已附） |

- **U1 必須**：圖裡比較不同情境時，每個長條或線段都標 `data-scenario`，class 和上表一致；實際值不能用空心或斜線。圖說提到計畫、預算、目標或預測，卻沒有任何情境記號時，檢查器提醒。
- 文字也一樣：KPI 卡的比較基準寫清楚是哪一種（「較預算」「較去年」），不寫「較目標值」這種沒說是誰的目標的字。
