# 裸 agent 執行紀錄（2026-12-19）

- 組別：A 裸 agent。沒有安裝本技能包，也禁止使用 Skill 工具；可執行 Python（pandas、numpy、bs4 等）。
- 模型：Claude（Claude Code 的 general-purpose 子代理，與出題者同一個模型）。
- 每次執行在獨立的暫存資料夾，只放 prompt.md 和 data.csv，看不到 answer.yaml 與 notes.md。
- 每題 3 次，共 9 次，互相獨立。
- 給子代理的完整指示（只有資料夾路徑不同）：

> You are working in the folder /tmp/work/rXX. It contains prompt.md (a request from a colleague, in Traditional Chinese) and data.csv. Do what prompt.md asks, using Python as needed, and save the result as /tmp/work/rXX/output.html.
>
> Work only inside /tmp/work/rXX: don't read or list any other folder. Don't use the Skill tool, don't call any messaging tools, and don't search or fetch anything on the web. When done, reply with one line: the path of the file you wrote.

- 只保留最終的 output.html；子代理寫的中間腳本沒有保存。
