# 刁鑽資料評測（v0，3 題）

程式碼以 MIT 授權（見 repo 根目錄的 `LICENSE`）。`cases/*/data.csv` 不放進 repo，第一次使用前先跑各題的 `generate.py` 產生（結果固定，雜湊記在 `answer.yaml`）。

## 結構

```
evals/
├── cases/<id>/          generate.py（固定種子）、data.csv、prompt.md、answer.yaml、notes.md
├── lib/caseio.py        產生器共用：寫 answer.yaml 並記錄 data.csv 的 SHA-256
├── score.py             只讀最終 HTML 與 answer.yaml 評分
├── judge_prompt.md      LLM 評審的 prompt 與輸出格式
├── tests/               評分程式自我檢查（故意誤導的樣本）
└── runs/<日期-組別>/     原始輸出、judgments.yaml、scores.json、summary.md
```

## 指令

```bash
python3 cases/01-simpson-channel/generate.py      # 重生資料與標準答案（結果固定）
python3 score.py one cases/03-partial-period path/to/output.html [--judgments j.yaml]
python3 score.py batch runs/2026-12-19-bare-agent  # 寫出 scores.json 與 summary.md
python3 tests/check_scorer.py
```

## 評分

發現陷阱 30、關鍵數字 25、結論正確 15、結構 10 由程式判定（結論正確需 LLM 補判方向）；洞察與行動品質 20 只由 LLM 評審。誤導＝建議了錯的決定、出現禁止結論，或開頭用了錯的數字而沒有同時給出正確數字。LLM 評審的判定寫在每次執行旁的 judgments.yaml，會覆蓋程式的誤導判定並註明來源。

結構檢查是 v0 的粗略版本：有標題、開頭 300 字內有數字、h2/h3 不超過 30 字、長度（摘要 900、備忘錄 1,200 個字單位）、結尾有 1 到 3 個行動或明確決策請求。還沒檢查圖型與 y 軸。
