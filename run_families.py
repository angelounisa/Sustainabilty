"""Indicator performance for 16 predefined families of variable combinations
(rainfall E or I_max with duration D, antecedent rainfall A_{3,7,14,30d}, and the soil
water variables VWC0 / dVWC of one sensor at a time).

Sensors: NV 15, 30, 60 cm; V 35, 60 cm (V 15 cm excluded: missing for L3/L4).
Same indicator, Youden threshold and leave-one-event-out CV as run_indicator.py
(fast implementation, verified against src/indicator.py).
Outputs: outputs/tables/T27_indicator_families.csv, T27b_indicator_families_by_gauge.csv
Usage:  python run_families.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from src import indicator as ind, indicator_fast as fast

CFG = yaml.safe_load(open("config.yaml"))
P = {k: Path(v) for k, v in CFG["paths"].items()}
IC = CFG["indicator"]
EV = pd.read_pickle(P["processed"] / "events.pkl")
GAUGES = list(CFG["rain_gauges"].values())
ANT = ["A3d_mm", "A7d_mm", "A14d_mm", "A30d_mm"]
SENS = ["NV_15", "NV_30", "NV_60", "V_35", "V_60"]
W = {s: f"{s.split('_')[0]}_VWC0_{s.split('_')[1]}" for s in SENS}
DW = {s: f"{s.split('_')[0]}_dVWC_{s.split('_')[1]}" for s in SENS}
FAMS = [  # (id, label, list of (combo, sensor, window))
    (1, "E + D", [(("E_mm", "D_h"), None, None)]),
    (2, "E + D + A", [(("E_mm", "D_h", a), None, a) for a in ANT]),
    (3, "I + D", [(("Imax_mmh", "D_h"), None, None)]),
    (4, "I + D + A", [(("Imax_mmh", "D_h", a), None, a) for a in ANT]),
    (5, "E + D + VWC0", [(("E_mm", "D_h", W[s]), s, None) for s in SENS]),
    (6, "E + D + ΔVWC", [(("E_mm", "D_h", DW[s]), s, None) for s in SENS]),
    (7, "E + D + ΔVWC + VWC0", [(("E_mm", "D_h", DW[s], W[s]), s, None) for s in SENS]),
    (8, "I + D + ΔVWC", [(("Imax_mmh", "D_h", DW[s]), s, None) for s in SENS]),
    (9, "I + D + VWC0", [(("Imax_mmh", "D_h", W[s]), s, None) for s in SENS]),
    (10, "E + D + VWC0 + A", [(("E_mm", "D_h", W[s], a), s, a) for s in SENS for a in ANT]),
    (11, "E + D + ΔVWC + A", [(("E_mm", "D_h", DW[s], a), s, a) for s in SENS for a in ANT]),
    (12, "E + D + ΔVWC + VWC0 + A", [(("E_mm", "D_h", DW[s], W[s], a), s, a) for s in SENS for a in ANT]),
    (13, "I + D + ΔVWC + A", [(("Imax_mmh", "D_h", DW[s], a), s, a) for s in SENS for a in ANT]),
    (14, "I + D + VWC0 + A", [(("Imax_mmh", "D_h", W[s], a), s, a) for s in SENS for a in ANT]),
    (15, "I + D + ΔVWC + VWC0", [(("Imax_mmh", "D_h", DW[s], W[s]), s, None) for s in SENS]),
    (16, "I + D + ΔVWC + VWC0 + A", [(("Imax_mmh", "D_h", DW[s], W[s], a), s, a) for s in SENS for a in ANT]),
]
POOL = sorted({v for _, _, cl in FAMS for c, _, _ in cl for v in c})
SIGN = np.ones(len(POOL))                      # all variables: larger = more critical
need = sorted({f for c in IC["fixed"].values() for f in c} | set(IC["select_rain"]) | set(IC["select_water"]) | set(POOL))

cubes, ys, Xs = {}, {}, {}
for g in GAUGES:
    D = EV[EV.gauge == g].dropna(subset=need).reset_index(drop=True)
    Xs[g], ys[g] = D[POOL].to_numpy(float), D.Y.to_numpy(int)
    cubes[g] = fast.percentile_cube(Xs[g], ys[g], SIGN)
    for c in [(0, 1), (0, 2, 5), (1, 3, 6, 9)]:
        s1, t1, a1 = ind.loo_fixed(Xs[g][:, c], ys[g], SIGN[list(c)])
        s2, t2, a2 = fast.loo_from_cube(cubes[g][list(c)], ys[g])
        assert np.allclose(s1, s2) and (a1 == a2).all()

rows, rows_g = [], []
for fid, flab, cl in FAMS:
    for c, s, a in cl:
        idx = [POOL.index(v) for v in c]
        tot = np.zeros(4, int); tss = []
        for g in GAUGES:
            y = ys[g]
            sc, tau, al = fast.loo_from_cube(cubes[g][idx], y)
            TP, FN = int((al & (y == 1)).sum()), int((~al & (y == 1)).sum())
            FP, TN = int((al & (y == 0)).sum()), int((~al & (y == 0)).sum())
            tot += [TP, FN, FP, TN]; tss.append(TP / (TP + FN) - FP / (FP + TN))
            rows_g.append(dict(family=fid, combo=" + ".join(c), gauge=g, n=len(y), TP=TP, FN=FN, FP=FP, TN=TN,
                               TSS=tss[-1], tau_median=float(np.median(tau))))
        TP, FN, FP, TN = tot
        rows.append(dict(family=fid, family_label=flab, combo=" + ".join(c), k=len(c), sensor=s or "", window=a or "",
                         TP=TP, FN=FN, FP=FP, TN=TN, POD=TP / (TP + FN), POFD=FP / (FP + TN),
                         FAR=FP / (TP + FP) if TP + FP else np.nan, TSS=TP / (TP + FN) - FP / (FP + TN),
                         TSS_min=min(tss), TSS_max=max(tss)))
R = pd.DataFrame(rows)
R.to_csv(P["tables"] / "T27_indicator_families.csv", index=False, float_format="%.4g")
pd.DataFrame(rows_g).to_csv(P["tables"] / "T27b_indicator_families_by_gauge.csv", index=False, float_format="%.4g")
pd.set_option("display.width", 250)
print(len(R), "combinations; n events per gauge:", {g: len(ys[g]) for g in GAUGES})
summ = R.groupby(["family", "family_label"]).agg(n=("TSS", "size"), TSS_median=("TSS", "median"), TSS_best=("TSS", "max")).reset_index()
best = R.loc[R.groupby("family").TSS.idxmax(), ["family", "combo", "TP", "FN", "FP", "POD", "POFD", "FAR", "TSS", "TSS_min"]]
print(summ.merge(best, on="family").round(2).to_string(index=False))
