"""Indicator performance of every combination that includes VWC at 60 cm (V and NV).

Same indicator, threshold rule and leave-one-event-out CV as run_indicator.py.
Outputs: outputs/tables/T24_indicator_VWC60_combinations.csv, Fig21_indicator_VWC60.png
Usage:  python run_vwc60.py
"""
from itertools import combinations
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

from src import indicator as ind

CFG = yaml.safe_load(open("config.yaml"))
P = {k: Path(v) for k, v in CFG["paths"].items()}
IC = CFG["indicator"]
EV = pd.read_pickle(P["processed"] / "events.pkl")
GAUGES = list(CFG["rain_gauges"].values())
R = IC["select_rain"]
W60 = ["NV_VWC0_60", "V_VWC0_60", "NV_dVWC_60", "V_dVWC_60"]
# same common sample as run_indicator.py (+ NV_dVWC_60, which has no extra missing values: checked below)
need = sorted({f for c in IC["fixed"].values() for f in c} | set(R) | set(IC["select_water"]))
for g in GAUGES:
    D = EV[EV.gauge == g].dropna(subset=need)
    assert D.NV_dVWC_60.notna().all(), g

combos = [(w,) for w in W60] + [("NV_VWC0_60", "V_VWC0_60"), ("NV_dVWC_60", "V_dVWC_60")]
combos += [(r, w) for r in R for w in W60]
combos += [(a, b, w) for a, b in combinations(R, 2) for w in W60]
combos += [(r, "NV_VWC0_60", "V_VWC0_60") for r in R] + [(r, "NV_dVWC_60", "V_dVWC_60") for r in R]
combos += [("E_mm", "A7d_mm", "NV_VWC0_15", w) for w in W60]          # 4-var: best pre-event pair + 60 cm
rows = []
for g in GAUGES:
    D = EV[EV.gauge == g].dropna(subset=need).reset_index(drop=True)
    y = D.Y.to_numpy(int)
    for c in combos:
        X = D[list(c)].to_numpy(float)
        sc, tau, al = ind.loo_fixed(X, y, np.ones(len(c)))   # all oriented 'higher = more critical'
        rows.append(dict(gauge=g, combo=" + ".join(c), k=len(c), **ind.metrics(y, al, sc)))
T = pd.DataFrame(rows)


def kind(c):
    v = [x for x in c.split(" + ") if x in W60]
    site = "+".join(sorted({x.split("_")[0] for x in v}))
    typ = "+".join(sorted({"VWC0" if "VWC0" in x else "ΔVWC" for x in v}))
    return f"{typ} 60 ({site})"


S = T.groupby(["combo", "k"])[["TP", "FN", "FP", "TN"]].sum().reset_index()
S["POD"] = S.TP / (S.TP + S.FN); S["POFD"] = S.FP / (S.FP + S.TN); S["FAR"] = S.FP / (S.TP + S.FP)
S["TSS"] = S.POD - S.POFD
S = S.merge(T.groupby("combo").agg(TSS_min=("TSS", "min"), AUC_cv=("AUC_cv", "mean")).reset_index(), on="combo")
S["group"] = S.combo.apply(kind)
S = S.sort_values("TSS", ascending=False)
S.to_csv(P["tables"] / "T24_indicator_VWC60_combinations.csv", index=False, float_format="%.4g")
T.to_csv(P["tables"] / "T24b_indicator_VWC60_by_gauge.csv", index=False, float_format="%.4g")

# figure: heatmap rain x 60-cm variable (pairs) + distribution of triples by group
F = json.load(open(P["processed"] / "features.json"))
lab = {"E_mm": "E", "D_h": "D", "Imax_mmh": "I_max", "P3h_mm": "P_3h", "P6h_mm": "P_6h", "P24h_mm": "P_24h",
       "A7d_mm": "A_7d", "A30d_mm": "A_30d", "NV_VWC0_60": "VWC0 NV 60", "V_VWC0_60": "VWC0 V 60",
       "NV_dVWC_60": "ΔVWC NV 60", "V_dVWC_60": "ΔVWC V 60"}
ref = pd.read_csv(P["tables"] / "T20_indicator_performance_pooled.csv").set_index("strategy").TSS
Ss = S.set_index("combo")
fig, axs = plt.subplots(1, 2, figsize=(13, 5.2), gridspec_kw=dict(width_ratios=[1, 1.2]))
M = np.array([[Ss.loc[f"{r} + {w}", "TSS"] for w in W60] for r in R])
im = axs[0].imshow(M, cmap="RdYlGn", vmin=0, vmax=.9, aspect="auto")
for i in range(len(R)):
    for j in range(len(W60)):
        axs[0].text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=8)
axs[0].set_xticks(range(len(W60)), [lab[w] for w in W60], rotation=20)
axs[0].set_yticks(range(len(R)), [lab[r] for r in R])
axs[0].set_title(f"Rain + 60-cm variable: pooled TSS (CV)\nreference: rain alone E = {ref['E']:.2f}, "
                 f"E + VWC0 NV 15 = {ref['E + NV VWC0 15']:.2f}", fontsize=9)
plt.colorbar(im, ax=axs[0], shrink=.8)
tri = S[S.k == 3]
grp = tri.groupby("group").TSS.median().sort_values().index.tolist()
axs[1].boxplot([tri.TSS[tri.group == g_] for g_ in grp], orientation="horizontal", widths=.55)
axs[1].set_yticks(range(1, len(grp) + 1), [f"{g_} (n={int((tri.group == g_).sum())})" for g_ in grp], fontsize=8)
axs[1].axvline(ref["E"], color="r", ls="--", label=f"E alone ({ref['E']:.2f})")
axs[1].axvline(ref["E + NV VWC0 15"], color="g", ls="-.", label=f"E + VWC0 NV 15 ({ref['E + NV VWC0 15']:.2f})")
axs[1].set_xlabel("pooled TSS (CV)"); axs[1].legend(fontsize=8, loc="lower left")
axs[1].set_title("Three-variable indicators containing a 60-cm variable", fontsize=9)
fig.tight_layout(); fig.savefig(P["figures"] / "Fig21_indicator_VWC60.png", dpi=200); plt.close(fig)
pd.set_option("display.width", 250)
print(S.head(5).round(2).to_string(index=False))
