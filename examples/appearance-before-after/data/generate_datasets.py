"""產生對照實驗用的三份合成資料（固定亂數種子，可重現）。

python3 generate_datasets.py  → saas_metrics.csv、delivery_ops.csv、employee_survey.csv
"""
import csv
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent


def months(y0=2025, m0=1, y1=2026, m1=11):
    y, m = y0, m0
    while (y, m) <= (y1, m1):
        yield f"{y}-{m:02d}"
        m += 1
        if m == 13:
            y, m = y + 1, 1


def saas():
    """台灣 B2B SaaS 月指標。故事：整體 MRR 穩定成長，但東南亞 Starter 方案流失率自 2026 年 8 月上升。"""
    rng = random.Random(20261219)
    plans = {"Starter": 1490, "Pro": 4990, "Enterprise": 28000}
    regions = {"台灣": 1.0, "日本": 0.45, "東南亞": 0.35}
    base_cust = {"Starter": 900, "Pro": 260, "Enterprise": 30}
    rows = []
    for (plan, price), (region, w) in [(p, r) for p in plans.items() for r in regions.items()]:
        cust = int(base_cust[plan] * w)
        for i, mo in enumerate(months()):
            grow = 0.035 if region != "台灣" else 0.025
            new = max(0, int(cust * grow * rng.uniform(0.8, 1.2)))
            churn_rate = {"Starter": 0.022, "Pro": 0.012, "Enterprise": 0.004}[plan]
            if plan == "Starter" and region == "東南亞" and mo >= "2026-08":
                churn_rate = 0.055 + 0.006 * (int(mo[-2:]) - 8)
            churned = int(round(cust * churn_rate * rng.uniform(0.85, 1.15)))
            start_mrr = cust * price
            cust = cust + new - churned
            expansion = int(start_mrr * {"Starter": 0.004, "Pro": 0.009, "Enterprise": 0.012}[plan] * rng.uniform(0.7, 1.3))
            rows.append({"month": mo, "plan": plan, "region": region,
                         "customers_end": cust, "new_customers": new, "churned_customers": churned,
                         "new_mrr_twd": new * price, "expansion_mrr_twd": expansion,
                         "churned_mrr_twd": churned * price,
                         "mrr_end_twd": cust * price + expansion})
    write("saas_metrics.csv", rows)


def delivery():
    """三個倉、兩家物流商的每週配送。故事：B 物流每件便宜 9 元，但台中倉準時率自 2026 年第 30 週起掉到 88% 左右。"""
    rng = random.Random(4242)
    rows = []
    for wk in range(1, 49):
        for wh, vol in (("桃園倉", 5200), ("台中倉", 3100), ("高雄倉", 2400)):
            for carrier, cost, ontime in (("A 物流", 78, 0.962), ("B 物流", 69, 0.948)):
                share = 0.55 if carrier == "A 物流" else 0.45
                n = int(vol * share * rng.uniform(0.9, 1.1) * (1.25 if wk in (45, 46) else 1))
                ot = ontime
                if carrier == "B 物流" and wh == "台中倉" and wk >= 30:
                    ot = 0.885
                on_time = int(n * min(0.995, ot + rng.uniform(-0.01, 0.01)))
                damaged = int(n * rng.uniform(0.002, 0.004) * (1.6 if carrier == "B 物流" else 1))
                complaints = int((n - on_time) * rng.uniform(0.08, 0.12) + damaged * 0.5)
                rows.append({"week": f"2026-W{wk:02d}", "warehouse": wh, "carrier": carrier,
                             "shipments": n, "on_time": on_time, "damaged": damaged,
                             "complaints": complaints, "cost_twd": int(n * cost * rng.uniform(0.98, 1.02))})
    write("delivery_ops.csv", rows)


def survey():
    """兩年的員工調查逐筆回覆。故事：整體 eNPS 小降；業務部大跌；年資 1 年內的新人反而上升；業務部回覆率偏低。"""
    rng = random.Random(777)
    depts = {"業務部": 120, "研發部": 160, "客服部": 90, "行政部": 40, "行銷部": 50}
    rows, rid = [], 1
    for year in (2025, 2026):
        for dept, head in depts.items():
            resp_rate = 0.82 if not (dept == "業務部" and year == 2026) else 0.58
            for _ in range(int(head * resp_rate)):
                tenure = rng.choices(["未滿 1 年", "1–3 年", "3–5 年", "5 年以上"], [0.2, 0.35, 0.25, 0.2])[0]
                base = 3.6
                if dept == "業務部" and year == 2026:
                    base -= 0.7
                if tenure == "未滿 1 年" and year == 2026:
                    base += 0.4
                if dept == "研發部":
                    base += 0.15
                qs = [min(5, max(1, round(rng.gauss(base + d, 0.8)))) for d in (0.1, -0.2, 0.0, 0.2, -0.3)]
                enps = min(10, max(0, round(rng.gauss(base * 2.1 - 0.3, 1.8))))
                rows.append({"respondent_id": f"R{rid:05d}", "year": year, "department": dept,
                             "tenure_band": tenure, "q1_工作內容": qs[0], "q2_薪酬福利": qs[1],
                             "q3_主管支持": qs[2], "q4_團隊合作": qs[3], "q5_升遷發展": qs[4],
                             "enps_0_10": enps})
                rid += 1
    write("employee_survey.csv", rows)
    with open(OUT / "employee_headcount.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["year", "department", "headcount"])
        for y in (2025, 2026):
            for d, h in depts.items():
                w.writerow([y, d, h])


def write(name, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(name, len(rows), "rows")


if __name__ == "__main__":
    saas()
    delivery()
    survey()
