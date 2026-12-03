"""Indicator performance of all combinations (k >= 2) of soil-water variables:
antecedent VWC0 and event dVWC at every depth of both verticals.
V 15 cm is excluded because it is missing for landslides L3/L4 (sensor gap).

Same indicator, threshold rule and leave-one-event-out CV as run_indicator.py.
Outputs: outputs/tables/T25_indicator_VWC_dVWC_combinations.csv (+ _by_gauge)
Usage:  python run_vwc_combos.py
"""
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from src import indicator as ind

CFG = yaml.safe_load(open("config.yaml"))
P = {k: Path(v) for k, v in CFG["paths"].items()}
IC = CFG["indicator"]
EV = pd.read_pickle(P["processed"] / "events.pkl")
GAUGES = list(CFG["rain_gauges"].values())
POOL = ["NV_VWC0_15", "NV_VWC0_30", "NV_VWC0_60", "V_VWC0_35", "V_VWC0_60",
        "NV_dVWC_15", "NV_dVWC_30", "NV_dVWC_60", "V_dVWC_35", "V_dVWC_60"]
need = sorted({f for c in IC["fixed"].values() for f in c} | set(IC["select_rain"]) | set(IC["select_water"]))
combos = [c for k in range(2, len(POOL) + 1) for c in combinations(POOL, k)]
rows = []
for g in GAUGES:
    D = EV[EV.gauge == g].dropna(subset=need).reset_index(drop=True)
    assert D[POOL].notna().all().all(), g          # same common sample as the other indicators
    y = D.Y.to_numpy(int)
    for c in combos:
        sc, tau, al = ind.loo_fixed(D[list(c)].to_numpy(float), y, np.ones(len(c)))
        rows.append(dict(gauge=g, combo=" + ".join(c), k=len(c), **ind.metrics(y, al, sc)))
T = pd.DataFrame(rows)
S = T.groupby(["combo", "k"])[["TP", "FN", "FP", "TN"]].sum().reset_index()
S["POD"] = S.TP / (S.TP + S.FN); S["POFD"] = S.FP / (S.FP + S.TN); S["FAR"] = S.FP / (S.TP + S.FP)
S["TSS"] = S.POD - S.POFD
S = S.merge(T.groupby("combo").agg(TSS_min=("TSS", "min"), AUC_cv=("AUC_cv", "mean")).reset_index(), on="combo")
S["type"] = S.combo.apply(lambda c: "VWC0 only" if "dVWC" not in c else ("ΔVWC only" if "VWC0" not in c else "VWC0 + ΔVWC"))
S["sites"] = S.combo.apply(lambda c: "+".join(sorted({x.split("_")[0] for x in c.split(" + ")})))
S = S.sort_values("TSS", ascending=False)
S.to_csv(P["tables"] / "T25_indicator_VWC_dVWC_combinations.csv", index=False, float_format="%.4g")
T.to_csv(P["tables"] / "T25b_indicator_VWC_dVWC_by_gauge.csv", index=False, float_format="%.4g")
pd.set_option("display.width", 250)
print(len(S), "combinations")
print(S.groupby("k").TSS.agg(["count", "median", "max"]).round(3))
print(S.groupby("type").TSS.agg(["count", "median", "max"]).round(3))
print(S.groupby("sites").TSS.agg(["count", "median", "max"]).round(3))
print(S.head(12)[["combo", "k", "TP", "FN", "FP", "POD", "POFD", "TSS", "TSS_min"]].round(2).to_string(index=False))
print(S[S.type == "VWC0 only"].head(5)[["combo", "TP", "FN", "FP", "TSS", "TSS_min"]].round(2).to_string(index=False))
