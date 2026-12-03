"""Figure for the dashboard: indicators built only from soil-water variables (VWC0, dVWC), k >= 2.
Usage: python make_vwc_combo_figure.py   (after run_vwc_combos.py, run_indicator.py)"""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

T = Path("outputs/tables")
S = pd.read_csv(T / "T25_indicator_VWC_dVWC_combinations.csv")
ref = pd.read_csv(T / "T20_indicator_performance_pooled.csv").set_index("strategy").TSS
POOL = ["NV_VWC0_15", "NV_VWC0_30", "NV_VWC0_60", "V_VWC0_35", "V_VWC0_60",
        "NV_dVWC_15", "NV_dVWC_30", "NV_dVWC_60", "V_dVWC_35", "V_dVWC_60"]
lab = {v: v.replace("_VWC0_", " VWC0 ").replace("_dVWC_", " ΔVWC ") for v in POOL}
COL = {"VWC0 only": "#4a7fb5", "ΔVWC only": "#e8834c", "VWC0 + ΔVWC": "#7b7b7b"}
plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": .3, "axes.spines.top": False,
                     "axes.spines.right": False, "savefig.bbox": "tight"})
fig = plt.figure(figsize=(16, 13))
gs = fig.add_gridspec(2, 2, width_ratios=[1.2, 1], height_ratios=[1, 1.15], hspace=.45, wspace=.3)
a = fig.add_subplot(gs[0, 0]); rng = np.random.default_rng(0)
for t, c in COL.items():
    d = S[S.type == t]
    a.scatter(d.k + rng.uniform(-.25, .25, len(d)), d.TSS, s=8 if t == "VWC0 + ΔVWC" else 22, color=c,
              alpha=.45 if t == "VWC0 + ΔVWC" else .9, label=f"{t} (n={len(d)})", zorder=2 if t == "VWC0 + ΔVWC" else 3)
best = S.groupby("k").TSS.max()
a.plot(best.index, best.values, "k-o", ms=4, lw=1, label="best per k", zorder=4)
for nm, col, ls in [("E", "#c62828", "--"), ("E + NV VWC0 15", "#2e6b4f", "-."), ("E + P6h + A7d + NV VWC0 15", "#3f51b5", ":")]:
    a.axhline(ref[nm], color=col, ls=ls, lw=1.2, label=f"{nm}: {ref[nm]:.2f}")
a.set_xticks(range(2, 11)); a.set_xlabel("number of soil-water variables k"); a.set_ylabel("pooled TSS (leave-one-event-out)")
a.set_title("(a) All 1013 combinations of VWC0 and ΔVWC (V and NV, k = 2–10)", loc="left", fontweight="bold")
a.legend(fontsize=7.5, loc="upper center", bbox_to_anchor=(.5, -.12), ncol=3)
# (b) marginal effect of each variable
b = fig.add_subplot(gs[0, 1]); y = np.arange(len(POOL))
inc = [S.TSS[S.combo.str.contains(rf"\b{v}\b")].median() for v in POOL]
exc = [S.TSS[~S.combo.str.contains(rf"\b{v}\b")].median() for v in POOL]
for i in y:
    b.plot([exc[i], inc[i]], [i, i], color="#999", lw=1)
b.scatter(exc, y, color="#bbbbbb", edgecolor="k", lw=.4, s=40, label="median TSS of combinations WITHOUT the variable", zorder=3)
b.scatter(inc, y, color=["#4a7fb5" if "VWC0" in v else "#e8834c" for v in POOL], edgecolor="k", lw=.4, s=55,
          label="median TSS of combinations WITH the variable", zorder=4)
b.set_yticks(y, [lab[v] for v in POOL]); b.invert_yaxis(); b.set_xlabel("median pooled TSS")
b.set_title("(b) Effect of including each variable\n(blue: antecedent VWC0, orange: event ΔVWC)", loc="left", fontweight="bold")
b.legend(fontsize=7.5, loc="upper center", bbox_to_anchor=(.5, -.12), ncol=1)
# (c) top 15
c = fig.add_subplot(gs[1, :]); top = S.head(20).iloc[::-1]
c.barh(range(len(top)), top.TSS, color=[COL[t] for t in top.type])
c.scatter(top.TSS_min, range(len(top)), marker="|", s=90, color="k", label="worst gauge", zorder=3)
for i, r in enumerate(top.itertuples()):
    c.text(r.TSS + .01, i, f"{r.TP}/18 LS, {r.FP} FA", va="center", fontsize=7)
c.set_yticks(range(len(top)), [" + ".join(lab[x] for x in cb.split(" + ")) for cb in top.combo], fontsize=8)
c.set_xlim(0, 1.05); c.set_xlabel("pooled TSS")
c.axvline(ref["E"], color="#c62828", ls="--", lw=1, label=f"E alone: {ref['E']:.2f}")
c.set_title("(c) Top 20 combinations (selected on the same data: optimistic) — LS = landslides detected out of 18, FA = false alarms out of 186", loc="left", fontweight="bold")
c.legend(fontsize=7.5, loc="lower right")
fig.savefig("outputs/figures/Fig22_indicator_VWC_dVWC_combinations.png", dpi=200)
print("saved Fig22")
