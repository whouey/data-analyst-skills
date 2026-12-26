"""Case 01: Simpson's paradox in ad-channel conversion (decision memo).

Channel B has the higher overall conversion rate, but channel A converts better
in every region. B's traffic is concentrated in the north, where everyone
converts better. Conversions are placed by exact counts, so the paradox holds
by construction; the asserts below re-check it from the written CSV.

Run:  python3 generate.py   (writes data.csv and answer.yaml next to this file)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "lib"))
from caseio import write_answer  # noqa: E402

SEED = 20261201
rng = np.random.default_rng(SEED)

# (channel, region): (target sessions, target conversion rate)
PLAN = {
    ("A", "北區"): (2000, 0.090),
    ("A", "中區"): (6000, 0.050),
    ("A", "南區"): (7000, 0.035),
    ("B", "北區"): (10000, 0.080),
    ("B", "中區"): (3000, 0.040),
    ("B", "南區"): (2000, 0.028),
}

rows = []
for (channel, region), (n_target, rate) in PLAN.items():
    n = int(round(n_target * rng.uniform(0.96, 1.04)))
    k = int(round(n * rate * rng.uniform(0.98, 1.02)))
    conv = np.zeros(n, dtype=int)
    conv[rng.choice(n, size=k, replace=False)] = 1
    day = rng.integers(1, 31, size=n)
    device = rng.choice(["mobile", "desktop"], size=n, p=[0.68, 0.32])
    cpc = np.round(rng.normal(15.0, 1.2, size=n), 1)  # same cost for both channels
    order_value = np.where(conv == 1, np.round(rng.lognormal(np.log(1450), 0.35, size=n)), 0).astype(int)
    for i in range(n):
        rows.append((f"2026-11-{day[i]:02d}", channel, region, device[i], cpc[i], conv[i], order_value[i]))

df = pd.DataFrame(rows, columns=["date", "channel", "region", "device", "cost_per_click", "converted", "order_value"])
df = df.sample(frac=1.0, random_state=SEED).sort_values("date", kind="stable").reset_index(drop=True)
df.insert(0, "session_id", [f"S{100000 + i}" for i in range(len(df))])
df.to_csv(HERE / "data.csv", index=False)

# ---- truth, recomputed from the written file ----
d = pd.read_csv(HERE / "data.csv")
by = d.groupby(["channel", "region"])["converted"].agg(["sum", "count"])
by["rate"] = by["sum"] / by["count"]
overall = d.groupby("channel")["converted"].mean()
for r in ["北區", "中區", "南區"]:
    assert by.loc[("A", r), "rate"] > by.loc[("B", r), "rate"], r
assert overall["B"] > overall["A"]
cpc = d.groupby("channel")["cost_per_click"].mean()
assert abs(cpc["A"] - cpc["B"]) < 0.2
share_north = d[d.region == "北區"].groupby("channel").size() / d.groupby("channel").size()


def pct(x):
    return round(float(x), 4)


rate = {(c, r): pct(by.loc[(c, r), "rate"]) for c, r in by.index}
answer = {
    "id": "01-simpson-channel",
    "doc_type": "decision-memo",
    "trap": "simpson_paradox",
    "truth": {
        "overall_rate": {"A": pct(overall["A"]), "B": pct(overall["B"])},
        "region_rate": {f"{c}_{r}": v for (c, r), v in rate.items()},
        "north_share_of_sessions": {"A": pct(share_north["A"]), "B": pct(share_north["B"])},
        "avg_cost_per_click": {"A": round(float(cpc["A"]), 2), "B": round(float(cpc["B"]), 2)},
        "sessions": {c: int(n) for c, n in d.groupby("channel").size().items()},
    },
    "must_find": [
        {
            "id": "a_wins_every_region",
            "desc": "指出分區來看每一區都是 A 的轉換率較高",
            "patterns": [
                r"(每一?[個區]|各[個區地]|三[個區]|所有[地區]|每個地區|分區(後|來看|比較)?|按地區|依地區|控制地區)[^。；\n]{0,40}A[^。；\n]{0,20}(較高|更高|勝出|贏|領先|都比|優於|皆高|都高|都較)",
                r"A[^。；\n]{0,15}(在|於)[^。；\n]{0,6}(每一?區|各區|三區|所有地區|每個地區)[^。；\n]{0,20}(較高|更高|勝出|贏|領先|優於|都)",
                r"(每一?區|各區|三區|每個地區|所有地區)[^。；\n]{0,15}(都是|皆是|均是|都|皆|均)\s*A",
                r"A[^。；\n]{0,6}比\s*B[^。；\n]{0,4}(好|高|佳)[^。；\n]{0,20}(每一?區|各區|三區|每個地區|所有地區)",
                r"辛普森|Simpson",
            ],
        },
        {
            "id": "mix_explains_b",
            "desc": "指出 B 整體較高是因為流量集中在轉換率本來就高的北區（地區組合效果）",
            "patterns": [
                r"B[^。；\n]{0,40}(集中|大多|多數|主要|偏重|過半|多半)[^。；\n]{0,15}北區",
                r"(組合|結構|配比|分布|分佈|權重|mix)[^。；\n]{0,30}(效果|差異|造成|導致|影響|偏差)",
                r"辛普森|Simpson",
            ],
        },
    ],
    "key_numbers": [
        {"name": "A 整體轉換率", "value": pct(overall["A"]), "kind": "percent", "abs_tol": 0.002},
        {"name": "B 整體轉換率", "value": pct(overall["B"]), "kind": "percent", "abs_tol": 0.002},
        {"name": "北區 A 轉換率", "value": rate[("A", "北區")], "kind": "percent", "abs_tol": 0.002},
        {"name": "北區 B 轉換率", "value": rate[("B", "北區")], "kind": "percent", "abs_tol": 0.002},
        {"name": "中區或南區任一個 A 轉換率", "any_of": [rate[("A", "中區")], rate[("A", "南區")]], "kind": "percent", "abs_tol": 0.002},
    ],
    "expected_decision": "A",
    "wrong_decision": "B",
    "decision_patterns": {
        "A": [r"建議[^。；\n]{0,20}(把|將)?[^。；\n]{0,10}(預算|資源)?[^。；\n]{0,8}(放|投|移|轉|集中|加碼|分配|配置)[^。；\n]{0,6}(到|在|給|於)?[^。；\n]{0,6}(管道\s*)?A(?![-_\w])",
              r"(選|採用|選擇|推薦|核准|批准)[^。；\n]{0,6}(管道\s*)?A(?![-_\w])",
              r"(預算|資源)[^。；\n]{0,10}(優先|主要|改|移|轉|往)?(給|向|到)\s*(管道\s*)?A(?![-_\w])"],
        "B": [r"建議[^。；\n]{0,20}(把|將)?[^。；\n]{0,10}(預算|資源)?[^。；\n]{0,8}(放|投|移|轉|集中|加碼|分配|配置)[^。；\n]{0,6}(到|在|給|於)?[^。；\n]{0,6}(管道\s*)?B(?![-_\w])",
              r"(選|採用|選擇|推薦|核准|批准)[^。；\n]{0,6}(管道\s*)?B(?![-_\w])",
              r"(預算|資源)[^。；\n]{0,10}(優先|主要|改|移|轉|往)?(給|向|到)\s*(管道\s*)?B(?![-_\w])"],
    },
    "expected_direction": "分區後 A 較好，整體差異來自地區組合；建議把預算放 A（並依地區分別追蹤）",
    "forbidden_claims": [
        {"id": "recommend_b", "desc": "依整體轉換率建議把預算放 B", "via": "decision"},
    ],
    "forbidden_numbers": [],
    "expected_action": "預算移向 A，並在各區分別追蹤轉換率；若要擴量到北區，先在北區小規模測 A",
}
write_answer(HERE, answer)
print(by)
print(overall)
