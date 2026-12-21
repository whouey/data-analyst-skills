# 公開資料集前後對照（2026-12-19）

四個公開資料集各出一題，同一個 agent（Claude 子代理，各自乾淨的工作資料夾）不裝和裝規範各跑 2 次，再用 `skills/data-analyst/scripts/check_appearance.py` 逐條檢查。規範版本是 2026-12-19 更新後的 36 項（exec 只限董事長、執行長層級）。

| 情境 | 資料集 | 文件・讀者 | 授權 | 可再散布 | 不裝：通過 | 裝規範：通過 | 兩次不一致（不裝／裝） |
|---|---|---|---|---|---|---|---|
| `telco-churn` | IBM Telco Customer Churn | 決策備忘錄・行銷部副總 | 未標示（IBM 範例資料） | 不附檔，附下載腳本 | 16/34、14/34 | 33/33、33/33 | 5／0 |
| `online-retail` | UCI Online Retail II | 一頁式・執行長（exec） | CC BY 4.0 | 可以，但檔大，附下載腳本 | 12/36、15/36 | 36/36、36/36 | 7／0 |
| `bike-sharing` | UCI Bike Sharing | 決策備忘錄・營運部經理 | CC BY 4.0 | 可以，已附 | 17/34、17/34 | 33/33、33/33 | 5／0 |
| `tw-tourism` | 交通部觀光署 遊憩據點遊客人數 | 一頁式・國內旅遊組組長 | 政府資料開放授權條款第 1 版 | 可以，已附 | 16/36、16/36 | 36/36、36/36 | 4／0 |

- 每個情境：`prompt.md`（兩組題目相同）、`data/`（資料或下載腳本與 `SOURCE.md`）、`runs/<組>-<次>/output.html`、`reports/check-*.txt|json`、`reports/compare-*.txt|json`。
- `summary.json` 由 `summarize.py` 產生；展示頁由 `site/build_site.py` 產生。
- 不裝的那組不知道規範要的標記，`summary.json` 另外算了扣掉 M3、M5、M6、L1、G2 這 5 項後的分數（visible_pass）。
- 限制：規範和檢查器同一作者；只測一個模型、每組 2 次；沒有截圖和人工評審；規範只管外觀，同組兩次的分析數字仍可能不同（零售裝規範兩份淨銷售 901 萬與 897 萬英鎊）。
