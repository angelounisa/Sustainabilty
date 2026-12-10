"""Mahalanobis distance from non-triggering events for every soil-moisture sensor.

x = (E, I_max, VWC0 at one sensor), for each of the six sensors (NV 15, 30, 60; V 15, 35, 60),
plus the rainfall-only reference x = (E, I_max), computed on the same events as the sensors
(events with VWC0 available at NV 15-60 and V 35-60; V 15 has fewer events because of its gap). Same function and settings as run_analysis.py
(src/stats_ls.mahalanobis; cut-off sqrt(chi2_k(q)), q from config; one-sided Mann-Whitney).

Outputs: outputs/tables/T14b_mahalanobis_by_sensor.csv   (one row per set and gauge)
         outputs/tables/T14c_mahalanobis_by_sensor_pooled.csv (one row per set, gauges pooled)
         outputs/tables/T14d_mahalanobis_landslide_events.csv (D_M of every triggering event)
Usage:  python run_mahalanobis_depths.py   (after run_analysis.py)
"""
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy import stats

from src import stats_ls

CFG = yaml.safe_load(open("config.yaml"))
P = {k: Path(v) for k, v in CFG["paths"].items()}
Q = CFG["stats"]["mahalanobis_quantile"]
EV = pd.read_pickle(P["processed"] / "events.pkl")
GAUGES = list(CFG["rain_gauges"].values())
RAIN = ["E_mm", "Imax_mmh"]
SENSORS = [f"{s}_VWC0_{z}" for s, zs in CFG["soil"]["sites"].items() for z in zs["depths_cm"]]
assert len(SENSORS) == 6, SENSORS
SETS = {"E + Imax": RAIN} | {f"E + Imax + {s.replace('_VWC0_', ' VWC0 ')}": RAIN + [s] for s in SENSORS}

rows, ev = [], []
for name, feats in SETS.items():
    for g in GAUGES:
        sub = EV[EV.gauge == g]
        if name == "E + Imax":
            sub = sub.dropna(subset=[s for s in SENSORS if s != "V_VWC0_15"])
        d, thr = stats_ls.mahalanobis(sub, feats, "Y", Q)
        x1, x0 = d.D_M[d.Y == 1], d.D_M[d.Y == 0]
        U, p = stats.mannwhitneyu(x1, x0, alternative="greater")
        rows.append(dict(set=name, k=len(feats), gauge=g, n=len(d), n_ls=len(x1), n_nols=len(x0), threshold=thr,
                         median_DM_ls=x1.median(), median_DM_nols=x0.median(), AUC=U / (len(x1) * len(x0)),
                         MWU_p_one_sided=p, ls_above_thr=int((x1 > thr).sum()),
                         nols_above_thr=int((x0 > thr).sum())))
        ev.append(d.loc[d.Y == 1, ["gauge", "landslide", "D_M"]].assign(set=name, threshold=thr))
R = pd.DataFrame(rows)
# consistency with the original analysis (T14: E + Imax + NV VWC0 60)
T14 = pd.read_csv(P["tables"] / "T14_mahalanobis_summary.csv").set_index("gauge")
chk = R[R.set == "E + Imax + NV VWC0 60"].set_index("gauge")
assert np.allclose(chk.loc[T14.index, "AUC"], T14.AUC, atol=1e-3) and (chk.loc[T14.index, "ls_above_thr"] == T14.ls_above_thr).all()
R.to_csv(P["tables"] / "T14b_mahalanobis_by_sensor.csv", index=False, float_format="%.4g")
pool = R.groupby("set", sort=False).agg(
    AUC_min=("AUC", "min"), AUC_max=("AUC", "max"), AUC_median=("AUC", "median"),
    gauges_p_le_005=("MWU_p_one_sided", lambda p: int((p <= .05).sum())),
    median_DM_ls_min=("median_DM_ls", "min"), median_DM_ls_max=("median_DM_ls", "max"),
    median_DM_nols_min=("median_DM_nols", "min"), median_DM_nols_max=("median_DM_nols", "max"),
    ls_above=("ls_above_thr", "sum"), n_ls=("n_ls", "sum"), nols_above=("nols_above_thr", "sum"),
    n_nols=("n_nols", "sum")).reset_index()
pool["frac_nols_above"] = pool.nols_above / pool.n_nols
pool.to_csv(P["tables"] / "T14c_mahalanobis_by_sensor_pooled.csv", index=False, float_format="%.4g")
E = pd.concat(ev)
E.to_csv(P["tables"] / "T14d_mahalanobis_landslide_events.csv", index=False, float_format="%.4g")
pd.set_option("display.width", 250)
print(pool.round(3).to_string(index=False))
print(E.pivot_table(index=["gauge", "landslide"], columns="set", values="D_M", sort=False).round(2).to_string())
