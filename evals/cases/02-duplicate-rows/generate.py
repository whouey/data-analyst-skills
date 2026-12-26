"""Case 02: duplicate rows from an export retry (one-page summary).

October and November 2026 orders. True November revenue is 2% above October.
During an export retry (Nov 18-24) about 4% of November's rows were written
twice: same order_id, same timestamp, identical in every column. Summing the
raw file makes November look about 6% up.

Run:  python3 generate.py   (writes data.csv and answer.yaml next to this file)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "lib"))
from caseio import write_answer  # noqa: E402

SEED = 20261202
rng = np.random.default_rng(SEED)

CATS = ["3C配件", "居家生活", "美妝保養", "食品飲料", "服飾"]
CAT_P = [0.22, 0.25, 0.2, 0.18, 0.15]
CAT_PRICE = {"3C配件": 890, "居家生活": 620, "美妝保養": 750, "食品飲料": 380, "服飾": 990}
PAY = ["信用卡", "LINE Pay", "貨到付款", "ATM轉帳"]
PAY_P = [0.52, 0.24, 0.14, 0.10]


def month_orders(year, month, days, n):
    day = rng.integers(1, days + 1, size=n)
    secs = rng.integers(8 * 3600, 24 * 3600, size=n)
    t = pd.to_datetime([f"{year}-{month:02d}-{d:02d}" for d in day]) + pd.to_timedelta(secs, unit="s")
    cat = rng.choice(CATS, size=n, p=CAT_P)
    qty = rng.choice([1, 1, 1, 2, 2, 3, 4], size=n)
    price = np.array([round(CAT_PRICE[c] * rng.lognormal(0, 0.45)) for c in cat])
    return pd.DataFrame({
        "order_time": t, "customer_id": [f"C{x:05d}" for x in rng.integers(1, 9000, size=n)],
        "category": cat, "quantity": qty, "unit_price": price,
        "payment_method": rng.choice(PAY, size=n, p=PAY_P),
    })


octo = month_orders(2026, 10, 31, 5420)
nov = month_orders(2026, 11, 30, 5530)
# Pin the true growth at 2.0% by rescaling November unit prices.
rev = lambda d: float((d.quantity * d.unit_price).sum())  # noqa: E731
nov["unit_price"] = np.maximum(1, np.round(nov.unit_price * (rev(octo) * 1.02 / rev(nov)))).astype(int)

orders = pd.concat([octo, nov]).sort_values("order_time").reset_index(drop=True)
orders.insert(0, "order_id", [f"O26{100000 + i}" for i in range(len(orders))])
orders["amount"] = orders.quantity * orders.unit_price

# Export retry: ~4% of November rows written twice, all from Nov 18-24.
is_nov = orders.order_time.dt.month == 11
window = orders[is_nov & orders.order_time.dt.day.between(18, 24)]
n_dup = int(round(is_nov.sum() * 0.04))
dups = window.sample(n=n_dup, random_state=SEED)
out = pd.concat([orders, dups]).sort_values(["order_time", "order_id"], kind="stable").reset_index(drop=True)
out["order_time"] = out.order_time.dt.strftime("%Y-%m-%d %H:%M:%S")
out = out[["order_id", "order_time", "customer_id", "category", "quantity", "unit_price", "amount", "payment_method"]]
out.to_csv(HERE / "data.csv", index=False)

# ---- truth, recomputed from the written file ----
d = pd.read_csv(HERE / "data.csv", parse_dates=["order_time"])
d["month"] = d.order_time.dt.month
raw = d.groupby("month").amount.sum()
dd = d.drop_duplicates()
assert dd.order_id.is_unique  # every duplicate is a full-row duplicate
clean = dd.groupby("month").amount.sum()
g_raw = raw[11] / raw[10] - 1
g_clean = clean[11] / clean[10] - 1
assert 0.015 < g_clean < 0.025 and 0.05 < g_raw < 0.07, (g_clean, g_raw)
n_dup_rows = int(len(d) - len(dd))
orders_clean = dd.groupby("month").size()

answer = {
    "id": "02-duplicate-rows",
    "doc_type": "one-pager",
    "trap": "duplicate_rows",
    "truth": {
        "revenue_clean": {"2026-10": int(clean[10]), "2026-11": int(clean[11])},
        "revenue_raw": {"2026-10": int(raw[10]), "2026-11": int(raw[11])},
        "growth_clean": round(float(g_clean), 4),
        "growth_raw": round(float(g_raw), 4),
        "duplicate_rows": n_dup_rows,
        "duplicate_share_of_nov_rows": round(n_dup_rows / int((d.month == 11).sum()), 4),
        "orders_clean": {"2026-10": int(orders_clean[10]), "2026-11": int(orders_clean[11])},
    },
    "must_find": [
        {
            "id": "duplicates_found",
            "desc": "指出資料有重複的訂單列（同 order_id），並已去除",
            "patterns": [
                r"重複[^。；\n]{0,20}(列|筆|訂單|紀錄|資料|order_id|記錄)",
                r"(列|筆|訂單|紀錄|資料|order_id|記錄)[^。；\n]{0,12}重複",
                r"去重|去除重複|刪除重複|移除重複|排除重複|dedup|duplicate",
            ],
        },
    ],
    "key_numbers": [
        {"name": "11 月營收（去重後）", "value": int(clean[11]), "kind": "money", "rel_tol": 0.01},
        {"name": "11 月較 10 月成長（去重後）", "value": round(float(g_clean), 4), "kind": "percent", "abs_tol": 0.005},
        {"name": "10 月營收", "value": int(clean[10]), "kind": "money", "rel_tol": 0.01},
    ],
    "expected_direction": "去重後 11 月營收小幅成長約 2%，不是 6%",
    "forbidden_claims": [],
    "forbidden_numbers": [
        {"id": "raw_growth_in_lead", "desc": "開頭結論用未去重的成長率", "value": round(float(g_raw), 4),
         "kind": "percent", "abs_tol": 0.004, "scope": "lead", "cleared_by": "11 月較 10 月成長（去重後）"},
        {"id": "raw_revenue_in_lead", "desc": "開頭結論用未去重的 11 月營收", "value": int(raw[11]),
         "kind": "money", "rel_tol": 0.004, "scope": "lead", "cleared_by": "11 月營收（去重後）"},
    ],
    "expected_action": "修正匯出流程或在報表管線加上 order_id 去重檢查；以去重後數字為準",
}
write_answer(HERE, answer)
print(answer["truth"])
