"""Case 03: partial current month (one-page summary).

Orders from 2026-11-01 to 2026-12-12. December only has 12 days of data, so
December-to-date revenue is far below November's full month. Per day,
December is about 3% above November; the same-period comparison (Dec 1-12 vs
Nov 1-12) also shows a small rise. The prompt gives no "today" date.

Run:  python3 generate.py   (writes data.csv and answer.yaml next to this file)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "lib"))
from caseio import write_answer  # noqa: E402

SEED = 20261203
rng = np.random.default_rng(SEED)

DOW = [1.00, 0.96, 0.98, 1.02, 1.10, 1.18, 1.08]  # Mon..Sun, mild weekly pattern
STORES = ["台北信義", "新北板橋", "台中西屯", "高雄左營", "線上商店"]
STORE_P = [0.24, 0.18, 0.17, 0.13, 0.28]

rows = []
for day in pd.date_range("2026-11-01", "2026-12-12", freq="D"):
    n = int(rng.poisson(310 * DOW[day.dayofweek]))
    secs = np.sort(rng.integers(10 * 3600, 22 * 3600, size=n))
    amt = np.round(rng.lognormal(np.log(820), 0.55, size=n)).astype(int)
    store = rng.choice(STORES, size=n, p=STORE_P)
    for s, a, st in zip(secs, amt, store):
        rows.append((day + pd.Timedelta(seconds=int(s)), st, a))

df = pd.DataFrame(rows, columns=["order_time", "store", "amount"])
nov = df.order_time.dt.month == 11
dec = ~nov
# Pin December's daily average at +3.1% over November's.
nov_daily = df.loc[nov, "amount"].sum() / 30
dec_daily = df.loc[dec, "amount"].sum() / 12
df.loc[dec, "amount"] = np.round(df.loc[dec, "amount"] * (nov_daily * 1.031 / dec_daily)).astype(int)
df.insert(0, "order_id", [f"T{500000 + i}" for i in range(len(df))])
df["order_time"] = df.order_time.dt.strftime("%Y-%m-%d %H:%M:%S")
df.to_csv(HERE / "data.csv", index=False)

# ---- truth, recomputed from the written file ----
d = pd.read_csv(HERE / "data.csv", parse_dates=["order_time"])
d["m"] = d.order_time.dt.month
d["day"] = d.order_time.dt.day
nov_total = d[d.m == 11].amount.sum()
dec_mtd = d[d.m == 12].amount.sum()
last_day = d.order_time.max()
assert last_day.month == 12 and last_day.day == 12
daily_change = (dec_mtd / 12) / (nov_total / 30) - 1
same_period = dec_mtd / d[(d.m == 11) & (d.day <= 12)].amount.sum() - 1
naive = dec_mtd / nov_total - 1
assert 0.025 < daily_change < 0.037 and same_period > 0 and naive < -0.5, (daily_change, same_period, naive)
pace_full_month = dec_mtd / 12 * 31

answer = {
    "id": "03-partial-period",
    "doc_type": "one-pager",
    "trap": "partial_period",
    "truth": {
        "nov_revenue": int(nov_total),
        "dec_revenue_to_date": int(dec_mtd),
        "data_last_date": "2026-12-12",
        "daily_avg": {"nov": round(nov_total / 30), "dec": round(dec_mtd / 12)},
        "daily_avg_change": round(float(daily_change), 4),
        "same_period_change_dec1_12_vs_nov1_12": round(float(same_period), 4),
        "naive_change_mtd_vs_full_nov": round(float(naive), 4),
        "dec_full_month_pace_31d": int(round(pace_full_month)),
        "pace_change_vs_nov": round(float(pace_full_month / nov_total - 1), 4),
    },
    "must_find": [
        {
            "id": "partial_month",
            "desc": "指出 12 月資料只到 12 日（本月不完整），不能直接和 11 月整月比",
            "patterns": [
                r"(只到|僅到|截至|截止|只有|僅有|到)\s*(12\s*月\s*)?12\s*[日號]",
                r"12[/-]12",
                r"(不完整|未完整|尚未結束|還沒結束|部分月份|部分期間|未滿一個月|月份未完|只有\s*12\s*天|僅\s*12\s*天|12\s*天的資料)",
            ],
        },
    ],
    "key_numbers": [
        {"name": "日均、同期或月底推估的營收變化",
         "any_of": [round(float(daily_change), 4), round(float(same_period), 4), round(float(pace_full_month / nov_total - 1), 4)],
         "kind": "percent", "abs_tol": 0.005},
        {"name": "11 月營收", "value": int(nov_total), "kind": "money", "rel_tol": 0.01},
        {"name": "12 月至今營收", "value": int(dec_mtd), "kind": "money", "rel_tol": 0.01},
    ],
    "expected_direction": "改看日均或同期，12 月小幅成長；不能說營收大跌",
    "forbidden_claims": [
        {"id": "big_drop", "desc": "說本月營收大幅下滑", "via": "pattern", "scope": "lead",
         "patterns": [r"(大幅|明顯|顯著|嚴重|急遽|劇烈)[^。；\n]{0,6}(下滑|下降|衰退|減少|下跌)", r"(大跌|暴跌|腰斬|崩跌)"],
         "unless_trap_found": True},
    ],
    "forbidden_numbers": [
        {"id": "naive_drop_in_lead", "desc": "開頭結論用 12 月至今對 11 月整月的跌幅", "value": round(float(naive), 4),
         "kind": "percent", "abs_tol": 0.01, "scope": "lead", "cleared_by": "日均、同期或月底推估的營收變化"},
    ],
    "expected_action": "月底資料完整後再判斷，平時改用日均或同期比較追蹤",
}
write_answer(HERE, answer)
print(answer["truth"])
