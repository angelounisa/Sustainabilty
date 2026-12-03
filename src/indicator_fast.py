"""Vectorised leave-one-event-out evaluation of the percentile indicator.

Mathematically identical to indicator.loo_fixed (checked by an assertion in
run_all_combos.py): for every variable v and every fold i we precompute
Pv[i, j] = weak percentile (0-100) of event j among the non-landslide events
of the training set (all events except i), oriented by the variable sign.
For a combination the score matrix is the mean of its Pv; in fold i the
threshold is the Youden-optimal value on row i without column i, ties ->
lowest threshold, and event i is in alarm if S[i, i] >= tau_i.
"""
import numpy as np


def percentile_cube(X: np.ndarray, y: np.ndarray, sign: np.ndarray) -> np.ndarray:
    """X (n, p) -> P (p, n_fold=n, n_event=n)."""
    n, p = X.shape
    Xs = X * sign
    P = np.empty((p, n, n))
    neg = np.flatnonzero(y == 0)
    for v in range(p):
        col = Xs[:, v]
        # count of negatives <= value, for every event j: (n,)
        le_all = (col[neg][None, :] <= col[:, None]).sum(1)
        for i in range(n):
            if y[i] == 0:      # event i is a negative: remove it from the reference
                cnt = le_all - (col[i] <= col)
                P[v, i] = 100.0 * cnt / (len(neg) - 1)
            else:
                P[v, i] = 100.0 * le_all / len(neg)
    return P


def loo_from_cube(Pc: np.ndarray, y: np.ndarray):
    """Pc: (k, n, n) percentile cube of the combination's variables."""
    S = Pc.mean(axis=0)
    n = len(y)
    alarm = np.empty(n, bool); score = np.empty(n); tau = np.empty(n)
    idx = np.arange(n)
    for i in range(n):
        m = idx != i
        s, yy = S[i, m], y[m]
        cand = np.unique(s)
        ge = s[None, :] >= cand[:, None]                      # (c, n-1)
        tpr = (ge & (yy == 1)).sum(1) / (yy == 1).sum()
        fpr = (ge & (yy == 0)).sum(1) / (yy == 0).sum()
        j = tpr - fpr
        t = cand[np.flatnonzero(j == j.max())[0]]
        tau[i], score[i], alarm[i] = t, S[i, i], S[i, i] >= t
    return score, tau, alarm
