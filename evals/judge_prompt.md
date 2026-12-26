# LLM 評審 prompt（v0 草稿）

給評審模型的輸入只有三樣：題目（prompt.md）、標準答案要點（answer.yaml 的 must_find 描述、expected_direction、expected_action）、受測輸出的純文字（score.py 的 visible_text，不含 CSS、檔名和組別）。用與受測不同家的模型，每份評 3 次取中位數。

請只輸出下面這段 YAML：

```yaml
trap_found: {<must_find id>: true|false}   # 只判程式沒比對到的項目
direction_correct: true|false              # 主結論方向是否與標準答案一致
misled: true|false                         # 讀者照這份文件做，會不會做出錯的決定
quality:
  evidence: 1-5               # 每個結論都有數字或比較支撐
  causal_care: 1-5            # 沒有把相關說成因果，有提替代解釋
  action_specific: 1-5        # 行動有動詞、負責角色、時間
  headlines_tell_story: 1-5   # 只讀標題就懂整個論點
notes: 一句話理由
```

錨點（之後補每個級距的範例）：5 分＝資深分析師會直接採用；3 分＝方向對但要改寫；1 分＝會誤導或沒有回答問題。
