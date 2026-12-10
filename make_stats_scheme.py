"""Schematic of the statistical procedure of Section 3.3 (univariate, bivariate/multivariate,
cross-validated indicator). Output: paper/figures/FigS_statistical_procedure.png

Usage:  python make_stats_scheme.py
"""
import glob as _glob, os, pathlib
_plugins = os.environ.get("CS_PLUGINS") or (os.environ["CS_WORKDIR"].rpartition("/claude-science-work/")[0] if os.environ.get("CS_WORKDIR") else os.environ.get("HOME", "")) + "/.claude/plugins/synced/*"
try:
    _helper_files = [f for g in ("", "~g*") for f in _glob.glob(_plugins + "/claude-science" + g + "/skills/sci-core-figure-style/kernel.py") if os.path.isfile(f) and os.access(f, os.R_OK) and (_plugins == os.environ.get("CS_PLUGINS") or os.name == "posix" and all(not s.st_mode & (0o22 if s.st_gid else 2) and s.st_uid in (0, os.getuid()) for s in map(os.stat, [f, *list(pathlib.Path(f).parents)[:8]])))]
    exec(pathlib.Path(max(_helper_files, key=os.path.getctime) if len({f.rpartition("/claude-science")[0] for f in _helper_files}) == 1 else "/helpers-not-found").read_text(encoding="utf-8"))
except OSError:
    print("figure helpers not loaded")
    apply_figure_style = lambda **k: None
    render_check = lambda *a, **k: dict.fromkeys(("overlaps", "outside", "cut", "small", "on_data"), ())

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

apply_figure_style(sizes=(9, 8, 7))
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"],
                     "mathtext.fontset": "stix", "savefig.dpi": 600})

W, H = 6.5, 7.6
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
ax.set_xlim(0, 100); ax.set_ylim(10.5, 128)

COL = {"u": ("#fde0dc", "#c62828"), "b": ("#e3f2fd", "#1f5f9e"), "i": ("#e8f5e9", "#2e6b4f"),
       "d": ("#f2f2f2", "#555555"), "o": ("#fff8e1", "#8a6d00")}


def box(x, y, w, h, txt, kind, fs=8, bold=False, eq=None):
    fc, ec = COL[kind]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.35,rounding_size=1.0",
                                fc=fc, ec=ec, lw=.8))
    ax.text(x + w / 2, y + h / 2 + (1.5 if eq else 0), txt, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else None, linespacing=1.15)
    if eq:
        ax.text(x + w / 2, y + 0.6, eq, ha="center", va="bottom", fontsize=7, color=ec, style="italic")


def arrow(x0, y0, x1, y1, color="#444"):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=8, lw=.8, color=color,
                                 shrinkA=0, shrinkB=0))


# ---------------- data
box(1.5, 114.5, 90, 10.5,
    "Rainfall events of each gauge $\\mathcal{E}$ (IETD = 24 h, $E \\geq$ 10 mm), each with landslide label $y_j$\n"
    "($\\mathcal{L}$: triggering, $y_j=1$, $n_1$ = 3–4;  $\\mathcal{N}$: non-triggering, $y_j=0$)\n"
    "Variables: rainfall ($E$, $D$, $I_{max}$, $P_{3h}$–$P_{24h}$, $A_{3d}$–$A_{30d}$), VWC$_0$, ΔVWC, suction $s_0$;  "
    "each gauge analysed separately", "d", fs=8)
xs = [1.5, 32.5, 63.5]; cw = 28
for x in xs:
    arrow(x + cw / 2, 114.1, x + cw / 2, 109.6)

# ---------------- column headers
heads = [("3.3.1  Univariate\none variable at a time", "u"),
         ("3.3.2  Bivariate and\nmultivariate", "b"),
         ("3.3.3  Multi-variable indicator\nwith cross-validation", "i")]
for x, (t, k) in zip(xs, heads):
    box(x, 101.5, cw, 7.6, t, k, fs=9, bold=True)

# ---------------- column 1: univariate
c1 = [("Separation: AUC = probability that a\nlandslide event has the larger value\n(ties ½) = U/($n_1 n_0$)", "Eq. 4", 11.5),
      ("Strength and direction\nAUC* = max(AUC, 1 − AUC)\nRB = 2 AUC − 1", "Eq. 5", 11.5),
      ("Chance? Mann–Whitney test,\nHolm correction over the\nvariables of each gauge", None, 9.5),
      ("Position of the landslides:\norient by observed direction $d$,\npercentile $q_i$, median $\\tilde{q}$", "Eq. 6", 11.5),
      ("Descriptive threshold: Youden\n$J$ = TPR − FPR, max over\nobserved values → τ*, recall", "Eq. 7", 11.5)]
# ---------------- column 2: bivariate / multivariate
c2 = [("Plane (VWC$_0$, $E$), each sensor:\nkernel density of\nnon-triggering events", "Eq. 8 · Figure 9", 11.5),
      ("Antecedent profiles\n(15, 30/35, 60 cm) vs median\nand IQR of non-triggering events", "Salerno G.C. · Figure 10", 11.5),
      ("Mahalanobis distance $D_M$ from\nnon-triggering events: $x$ = ($E$, $I_{max}$,\nVWC$_0$ of each of the 6 sensors)", "Eq. 9", 11.5),
      ("Reference: rainfall only, $x$ = ($E$, $I_{max}$)\non the same events → contribution\nof soil moisture", None, 9.5),
      ("Anomalous if $D_M > (\\chi^2_{k;\\,0.95})^{1/2}$\n(2.45 for $k$ = 2; 2.80 for $k$ = 3);\nAUC of $D_M$, one-sided Mann–Whitney", None, 11)]
# ---------------- column 3: indicator
c3 = [("Orient each variable with a\nsign fixed a priori: $\\sigma$ = +1 rain,\nVWC; −1 suction", "Eq. 10", 11.5),
      ("Percentile of each variable among\nnon-triggering events (reference $\\mathcal{R}$);\nindicator $I_C$ = mean percentile", "Eqs. 11–12", 11.5),
      ("Leave-one-event-out: for each event $i$\nremove $i$ → $\\mathcal{R}_i$, threshold τ*$_i$\n(Youden) → classify $i$: is $I_C \\geq$ τ*$_i$ ?", "Eqs. 13–14", 11.5),
      ("Contingency table → POD, POFD,\nFAR, TSS; AUC$_{cv}$; pool the\n5 gauges, TSS$_{min}$", "Eq. 15", 11.5),
      ("Combinations: fixed, 455 triples,\n16 families; nested selection\ninside each fold", "Eq. 16 · Tables 9–10", 11.5)]

GAP = 2.3
for x, items, k in [(xs[0], c1, "u"), (xs[1], c2, "b"), (xs[2], c3, "i")]:
    y = 101.5 - 1.7
    for t, eq, h in items:
        y -= h
        box(x, y, cw, h - 0.6, t, k, fs=8, eq=eq)
        y -= GAP
ys_bottom = {}
for x, items in [(xs[0], c1), (xs[1], c2), (xs[2], c3)]:
    y = 101.5 - 1.7
    prev_bottom = 101.5 - 0.35
    for t, eq, h in items:
        y -= h
        top = y + h - 0.6 + 0.35
        arrow(x + cw / 2, prev_bottom - 0.05, x + cw / 2, top + 0.05)
        prev_bottom = y - 0.35
        y -= GAP
    ys_bottom[x] = prev_bottom

# leave-one-out loop arrow beside box 3 of column 3
yl = 101.5 - 1.7 - 11.5 - GAP - 11.5 - GAP - 11.5
ax.add_patch(FancyArrowPatch((xs[2] + cw + 0.6, yl + 1.5), (xs[2] + cw + 0.6, yl + 7.6),
                             connectionstyle="arc3,rad=0.9", arrowstyle="-|>", mutation_scale=7,
                             lw=.8, color=COL["i"][1]))
ax.text(xs[2] + cw + 4.3, yl + 4.5, "×n", fontsize=7, color=COL["i"][1], va="center", ha="left")

# ---------------- outputs
outs = [("Tables 7–8, Figures 7–8\n(§4.2–4.3)", xs[0]), ("Figures 9–10, Table X\n(§4.4)", xs[1]),
        ("Tables 9–10, Figures 11–13\n(§4.5–4.6)", xs[2])]
yo = 22.8
for t, x in outs:
    arrow(x + cw / 2, ys_bottom[x] - 0.05, x + cw / 2, yo + 6.2 + 0.35 + 0.05)
    box(x, yo, cw, 6.2, t, "o", fs=8)

# ---------------- in-sample vs out-of-sample band
ax.plot([xs[0], xs[1] + cw], [18.9, 18.9], color=COL["d"][1], lw=1)
ax.plot([xs[2], xs[2] + cw], [18.9, 18.9], color=COL["i"][1], lw=1)
ax.text((xs[0] + xs[1] + cw) / 2, 17.1, "in-sample: describes the observed events\n(thresholds and AUC are optimistic)",
        ha="center", va="top", fontsize=8, color=COL["d"][1])
ax.text(xs[2] + cw / 2, 17.1, "out-of-sample: each event is classified\nwithout being used to build the rule",
        ha="center", va="top", fontsize=8, color=COL["i"][1])

out = pathlib.Path("paper/figures/FigS_statistical_procedure.png")
fig.savefig(out, pad_inches=0.02)
found = render_check(fig, final_width_in=6.5, min_pt=7)
print({k: v for k, v in found.items() if v} or "nothing found")
from PIL import Image
im = Image.open(out); print("saved", out, im.size, "width in:", round(im.size[0] / 600, 2))
