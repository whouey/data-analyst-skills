# data-analyst-skills（資料分析師技能包）

給 AI agent 用的技能：把一份資料檔變成**一頁式摘要**或**決策備忘錄**，輸出單一 HTML 檔。每個數字都來自算出來的事實，寫之前先檢查常見的資料陷阱，而且不管跑幾次，長相都一樣。另有兩個選用功能，要求時才加：**同一份報表放繁中和英文**、按鈕切換，以及跟著系統的**深色主題**。範例和展示頁兩個都有開。

**線上展示頁：**[whouey.github.io/data-analyst-skills](https://whouey.github.io/data-analyst-skills/)，並排比較裝與不裝技能做出的報表，可切換中英文與深淺色。

[English](README.md) · [前後對照展示頁](https://whouey.github.io/data-analyst-skills/) · [外觀規範](skills/data-analyst/reference/appearance.md) · [評測](evals/)

## 為什麼要做

同一份銷售資料請 agent 寫兩次摘要，會拿到兩份長得不一樣的文件：配色不同、KPI 卡數量不同、一份用了九種字級、標題是主題而不是結論。每個月看這些報表的主管，每次都得重新適應。

這個技能包給 agent 固定的文件結構、一份附範本的外觀規範、繁體中文（台灣）在地化預設，以及一支會逐條回報哪裡不合規的檢查器。agent 交付前先把不過的地方修掉。

預設是跟你一步一步討論。agent 會在 5 個檢查點停下來，每次給 2 到 3 個選項：誰看、要做什麼決定；三個候選結論挑哪一個；用哪些 KPI 和圖型（要不要加選用功能）；初稿改哪裡；要不要把這次的選擇存進 `preferences.yaml`，下次只問有變的部分。中間的資料檢查和撰寫由 agent 自己做。說「直接做」它就一次做完，再列出它替你選了什麼。

## 內容

| 路徑 | 內容 |
|---|---|
| `skills/data-analyst/SKILL.md` | 技能本體：和使用者確認的 5 個檢查點（或快速模式），搭配從釐清需求到檢查完 HTML 的 8 個步驟 |
| `skills/data-analyst/reference/appearance.md` | 外觀規範 v0：版面、字級、顏色、數字格式、圖表、讀者情境；每條規則有編號，檢查器回報同一個編號 |
| `skills/data-analyst/reference/presets/zh-TW.*`、`en-US.*` | 報表兩種語言各自的預設：台灣用詞、全形標點、萬／億元；英文的 K/M/B 與日期 |
| `skills/data-analyst/reference/analysis-rules.md` | 資料檢查、事實類型、選圖與 22 條內容規則 |
| `skills/data-analyst/templates/` | 一頁式摘要與決策備忘錄範本，含設計變數；`bilingual-dark/` 是兩個選用功能都開的範例，`options/` 放它們的 CSS 與切換鈕；`preferences.yaml` 是偏好檔的欄位範例 |
| `skills/data-analyst/scripts/check_appearance.py` | 檢查器：最多 46 項，只用標準函式庫，結果固定；雙語或深色的報表會對每種語言、每種主題各跑一次，並檢查兩種語言成對、數字一致；`compare` 模式比對兩次輸出 |
| `evals/` | 陷阱題資料（辛普森悖論、重複列、不完整期間）、標準答案與評分程式 |
| `examples/` | 不裝與裝技能的 agent 原始輸出、檢查報告、盲評結果 |
| `site/` | 由 `examples/public-datasets` 產生的前後對照靜態展示頁 |

## 快速開始

把技能資料夾複製到 agent 的 skills 目錄，例如 Claude Code：

```sh
cp -r skills/data-analyst ~/.claude/skills/        # 或 <專案>/.claude/skills/
```

接著請它用資料檔寫摘要或備忘錄。要自己檢查任何 HTML 報表：

```sh
python3 skills/data-analyst/scripts/check_appearance.py output.html
python3 skills/data-analyst/scripts/check_appearance.py compare run1.html run2.html
```

這個技能包設計成搭配 Anthropic 官方的 data 外掛（[knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins)，Apache-2.0）一起用，不取代也不 fork 它。

## 目前的結果

以下都是同一個 Claude 模型透過 Claude Code 子代理執行，每次一個乾淨的工作資料夾，題目和資料相同；「裝技能」那組多給了 `skills/data-analyst` 資料夾。

**四個公開資料集**（`examples/public-datasets`，每組 2 次，規範 v0.2；加入圖表規則 G6–G9 與 U1 後，裝技能那組在 2026-12-27 重跑）：

| 情境 | 文件 | 不裝：通過率 | 裝技能 | 兩次不一致的檢查項（不裝／裝） |
|---|---|---|---|---|
| 電信客戶流失（IBM） | 決策備忘錄 | 61%、55% | 100%、100% | 6／2 |
| 線上零售（UCI Online Retail II） | 給執行長的一頁式摘要 | 47%、56% | 100%、100% | 7／0 |
| 共享單車（UCI Bike Sharing） | 決策備忘錄 | 64%、61% | 100%、100% | 5／2 |
| 台灣觀光（政府資料開放平臺） | 一頁式摘要 | 56%、56% | 100%、100% | 4／1 |

這批裝技能的題目另外要求了中英切換和深色，所以範例會展示兩個選用功能；沒這樣要求時，技能只做單一語言、淺色的報表。8 份在中文、英文、淺色、深色下都通過各自適用的全部 42–46 項。通過率扣掉了 10 項題目沒要求、沒裝技能的 agent 也不可能知道的檢查：5 項只看規範專用標記，5 項是雙語和深色。裝技能兩次之間剩下的差異，都是兩邊都合規的選擇，例如要不要放明細表。

**五個合成題目**（`examples/appearance-before-after`，每組 3 次，共 30 次，用的是加入雙語與深色之前的 v0 規範）：裝技能 15 份全部通過、跑多次 0 項不一致；不裝通過 44–58%，不一致 6–11 項。盲評 15 組裡有 12 組偏好裝技能的版本；輸掉的員工調查題促成兩次規範修改，改完後平均分數接近（7.7 對 7.3），但兩兩比較裝技能只贏 1 組、輸 2 組。

**資料陷阱**（`evals/`，3 題 × 3 次）：沒裝技能的 agent 每次都抓到陷阱，所以 v0 這三題太簡單，還看不出差別。下一步是加難題目、換較小的模型。

## 限制

- 規範和檢查器是同一個作者寫的，「裝技能」那組等於拿到考卷。結果證明的是規範能被穩定照做，不是這套設計最好看。
- 盲評的評審和受測者是同一個模型，而且共用範本讓裝技能的版本很好認。美感還沒有人工評過，repo 裡也沒有截圖。
- 只測了一個模型，較小的模型可能表現不同。
- 規範管的是外觀，不是分析。裝了技能的兩次輸出，數字仍可能不同（線上零售年增 3.0% 與 2.7%）。
- 檢查器看得出兩種語言有沒有成對、數字是否一致，但看不出英文寫得好不好、意思是否相同。這個 repo 的頁面還沒有人用瀏覽器實際打開過，深色是用色碼和對比度檢查的，不是用眼睛看的。
- 內容規則（N、C、I、W、A）還沒有程式檢查；規劃中的 `profile.py`、`facts.py`、`render.py`、`lint.py` 還沒寫。
- 還沒跟官方 data 外掛、以及兩者疊加做比較。

## 接下來

1. 加難陷阱題（v0 補到 14 題，再到 24 題），並在較小模型上跑。
2. 算事實的腳本與內容檢查器，讓正文每個數字都能用程式追到來源。
3. 四組評測：裸 agent、官方 data 外掛、本技能包、兩者疊加；評審做人工校準。
4. 更多語言組合（英文為主的報表、其他語言）。

## 授權

- 程式、範本、評測、範例與展示頁：[MIT](LICENSE)。
- `skills/data-analyst/reference/` 裡的規則文件：[CC BY-SA 4.0](LICENSE-CC-BY-SA-4.0.txt)，因為部分規則改寫自國際商業溝通標準（IBCS®）。
- 附帶的資料集維持各自的授權，見 [NOTICE.md](NOTICE.md)。

規則參考了 IBCS、英國國家統計局（ONS）服務手冊、英國皇家統計學會，以及 [CREDITS.md](CREDITS.md) 列出的作者。

歡迎貢獻，特別是新的陷阱題，請看 [CONTRIBUTING.md](CONTRIBUTING.md)。
