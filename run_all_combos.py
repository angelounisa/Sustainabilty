"""Indicator performance of combinations of ALL variable families:
rainfall (8), antecedent VWC0 (5), event dVWC (5), antecedent suction s0 (3).
V 15 cm VWC/dVWC excluded (missing for L3/L4).

- exhaustive evaluation of every combination with k = 2 ... K_EXH variables
- forward selection (one variable added at a time, maximising pooled TSS) up to all 21 variables
Same indicator, Youden threshold and leave-one-event-out CV as run_indicator.py
(fast implementation src/indicator_fast.py, checked against src/indicator.py).

Outputs: outputs/tables/T26_indicator_all_families_k2-5.csv, T26b_forward_selection.csv,
         outputs/figures/Fig23_indicator_all_families.png
Usage:  python run_all_combos.py
"""
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

from src import indicator as ind, indicator_fast as fast

K_EXH = 5
CFG = yaml.safe_load(open("config.yaml"))
P = {k: Path(v) for k, v in CFG["paths"].items()}
IC = CFG["indicator"]
EV = pd.read_pickle(P["processed"] / "events.pkl")
GAUGES = list(CFG["rain_gauges"].values())
RAIN = IC["select_rain"]
VWC0 = ["NV_VWC0_15", "NV_VWC0_30", "NV_VWC0_60", "V_VWC0_35", "V_VWC0_60"]
DVWC = ["NV_dVWC_15", "NV_dVWC_30", "NV_dVWC_60", "V_dVWC_35", "V_dVWC_60"]
SUC = ["NV_s0_15", "NV_s0_30", "V_s0_15"]
POOL = RAIN + VWC0 + DVWC + SUC
FAM = {**{v: "R" for v in RAIN}, **{v: "W" for v in VWC0}, **{v: "Δ" for v in DVWC}, **{v: "S" for v in SUC}}
SIGN = np.array([-1.0 if FAM[v] == "S" else 1.0 for v in POOL])
need = sorted({f for c in IC["fixed"].values() for f in c} | set(RAIN) | set(IC["select_water"]))

cubes, ys = {}, {}
for g in GAUGES:
    D = EV[EV.gauge == g].dropna(subset=need).reset_index(drop=True)
    assert D[POOL].notna().all().all(), g
    X, y = D[POOL].to_numpy(float), D.Y.to_numpy(int)
    cubes[g], ys[g] = fast.percentile_cube(X, y, SIGN), y
    # equivalence check with the reference implementation on a few combinations
    for c in [(0,), (0, 8), (1, 4, 13), (2, 9, 15, 18)]:
        s1, t1, a1 = ind.loo_fixed(X[:, c], y, SIGN[list(c)])
        s2, t2, a2 = fast.loo_from_cube(cubes[g][list(c)], y)
        assert np.allclose(s1, s2) and np.allclose(t1, t2) and (a1 == a2).all(), (g, c)
print("fast implementation verified against indicator.loo_fixed")


def evaluate(c):
    tot = np.zeros(4, int); tss = []
    for g in GAUGES:
        y = ys[g]
        sc, tau, al = fast.loo_from_cube(cubes[g][list(c)], y)
        TP = int((al & (y == 1)).sum()); FN = int((~al & (y == 1)).sum())
        FP = int((al & (y == 0)).sum()); TN = int((~al & (y == 0)).sum())
        tot += [TP, FN, FP, TN]; tss.append(TP / (TP + FN) - FP / (FP + TN))
    TP, FN, FP, TN = tot
    fams = "".join(sorted({FAM[POOL[i]] for i in c}, key="RWΔS".index))
    return dict(combo=" + ".join(POOL[i] for i in c), k=len(c), families=fams, TP=TP, FN=FN, FP=FP, TN=TN,
                POD=TP / (TP + FN), POFD=FP / (FP + TN), TSS=TP / (TP + FN) - FP / (FP + TN), TSS_min=min(tss))


rows = [evaluate(c) for k in range(2, K_EXH + 1) for c in combinations(range(len(POOL)), k)]
S = pd.DataFrame(rows).sort_values("TSS", ascending=False)
S.to_csv(P["tables"] / "T26_indicator_all_families_k2-5.csv", index=False, float_format="%.4g")
print(len(S), "combinations evaluated exhaustively")

# forward selection on the full pool (greedy, pooled TSS; ties -> higher worst-gauge TSS)
sel, fw = [], []
while len(sel) < len(POOL):
    best = max((evaluate(tuple(sel + [j])) | {"add": POOL[j]} for j in range(len(POOL)) if j not in sel),
               key=lambda r: (r["TSS"], r["TSS_min"]))
    sel.append(POOL.index(best["add"])); fw.append(best)
FW = pd.DataFrame(fw)
FW.to_csv(P["tables"] / "T26b_forward_selection.csv", index=False, float_format="%.4g")

# ------------------------------------------------------------------ figure
ref = pd.read_csv(P["tables"] / "T20_indicator_performance_pooled.csv").set_index("strategy").TSS
lab = {"E_mm": "E", "D_h": "D", "Imax_mmh": "Imax", "P3h_mm": "P3h", "P6h_mm": "P6h", "P24h_mm": "P24h",
       "A7d_mm": "A7d", "A30d_mm": "A30d"}
def L(v):
    return lab.get(v, v.replace("_VWC0_", " VWC0 ").replace("_dVWC_", " ΔVWC ").replace("_s0_", " s0 "))
FAMNAME = {"R": "rain", "W": "VWC0", "Δ": "ΔVWC", "S": "suction"}
def fam_label(f):
    return " + ".join(FAMNAME[x] for x in f)
plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": .3, "axes.spines.top": False,
                     "axes.spines.right": False, "savefig.bbox": "tight"})
fig = plt.figure(figsize=(17, 14))
gs = fig.add_gridspec(2, 2, width_ratios=[1.1, 1], height_ratios=[1, 1.1], hspace=.42, wspace=.38)
# (a) TSS by family composition (box) for k = 2..5
a = fig.add_subplot(gs[0, 0])
order = S.groupby("families").TSS.median().sort_values().index.tolist()
a.boxplot([S.TSS[S.families == f] for f in order], orientation="horizontal", widths=.6, showfliers=False)
a.set_yticks(range(1, len(order) + 1), [f"{fam_label(f)} (n={int((S.families == f).sum())})" for f in order], fontsize=7.5)
for nm, col, ls in [("E", "#c62828", "--"), ("E + NV VWC0 15", "#2e6b4f", "-.")]:
    a.axvline(ref[nm], color=col, ls=ls, lw=1.2, label=f"{nm}: {ref[nm]:.2f}")
a.set_xlabel("pooled TSS (leave-one-event-out)")
a.set_title(f"(a) All {len(S)} combinations with k = 2–{K_EXH}, by variable families", loc="left", fontweight="bold")
a.legend(fontsize=8, loc="lower right")
# (b) best per k and families + forward selection
b = fig.add_subplot(gs[0, 1])
for f, col in [("R", "#c62828"), ("RW", "#2e6b4f"), ("RΔ", "#e8834c"), ("RS", "#7b1fa2"), ("WΔ", "#4a7fb5")]:
    d = S[S.families == f].groupby("k").TSS.max()
    b.plot(d.index, d.values, "-o", color=col, ms=4, label=f"best {fam_label(f)} only")
d = S.groupby("k").TSS.max(); b.plot(d.index, d.values, "k-s", ms=5, lw=2, label="best overall (exhaustive)")
b.plot(FW.k, FW.TSS, ":", color="k", marker=".", label="forward selection (k up to 21)")
b.plot(FW.k, FW.TSS_min, ":", color="#999", label="forward selection, worst gauge")
b.axhline(ref["E"], color="#c62828", ls="--", lw=.8)
b.set_xlabel("number of variables k"); b.set_ylabel("pooled TSS"); b.set_xticks(range(1, 22, 2))
b.set_title("(b) Best TSS vs number of variables", loc="left", fontweight="bold")
b.legend(fontsize=7.5, loc="lower left")
# (c) top 25
c = fig.add_subplot(gs[1, :]); top = S.head(25).iloc[::-1]
cols = {"R": "#c62828", "W": "#4a7fb5", "Δ": "#e8834c", "S": "#7b1fa2"}
c.barh(range(len(top)), top.TSS, color="#5c8f74")
c.scatter(top.TSS_min, range(len(top)), marker="|", s=90, color="k", zorder=3, label="worst gauge")
for i, r in enumerate(top.itertuples()):
    c.text(r.TSS + .01, i, f"{r.TP}/18 LS, {r.FP} FA  [{fam_label(r.families)}]", va="center", fontsize=7)
c.set_yticks(range(len(top)), [" + ".join(L(v) for v in cb.split(" + ")) for cb in top.combo], fontsize=7.5)
c.axvline(ref["E"], color="#c62828", ls="--", lw=1, label=f"E alone: {ref['E']:.2f}")
c.axvline(ref["E + NV VWC0 15"], color="#2e6b4f", ls="-.", lw=1, label=f"E + NV VWC0 15: {ref['E + NV VWC0 15']:.2f}")
c.set_xlim(0, 1.15); c.set_xlabel("pooled TSS")
c.set_title("(c) Top 25 combinations (selected on the same data: optimistic) — LS = landslides detected / 18, FA = false alarms / 186",
            loc="left", fontweight="bold")
c.legend(fontsize=8, loc="lower right")
fig.savefig(P["figures"] / "Fig23_indicator_all_families.png", dpi=200)
pd.set_option("display.width", 250)
print(S.groupby("families").TSS.agg(["count", "median", "max"]).sort_values("median").round(3))
print(S.groupby("k").TSS.agg(["count", "median", "max"]).round(3))
print(S.head(15)[["combo", "families", "TP", "FN", "FP", "TSS", "TSS_min"]].round(2).to_string(index=False))
print(FW[["k", "add", "TP", "FP", "TSS", "TSS_min"]].round(2).to_string(index=False))
