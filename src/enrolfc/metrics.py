"""Accuracy, calibration and comparison measures for forecasts."""

from __future__ import annotations

import numpy as np
from scipy import stats


def mase_scale(train: np.ndarray) -> float:
    """Mean absolute one-step naive error in the training window (Hyndman and Koehler, 2006)."""
    d = np.abs(np.diff(np.asarray(train, dtype=float)))
    return float(np.mean(d))


def interval_score(actual, lower, upper, level: int) -> np.ndarray:
    """Interval score of Gneiting and Raftery (2007): width plus a penalty for misses.

    Lower is better. A central (1 - alpha) interval pays its width, plus 2/alpha times
    the distance by which the actual value falls outside it.
    """
    a = np.asarray(actual, dtype=float)
    lo = np.asarray(lower, dtype=float)
    hi = np.asarray(upper, dtype=float)
    alpha = 1 - level / 100
    below = (lo - a) * (a < lo)
    above = (a - hi) * (a > hi)
    return (hi - lo) + (2 / alpha) * (below + above)


def covered(actual, lower, upper) -> np.ndarray:
    a = np.asarray(actual, dtype=float)
    return ((a >= np.asarray(lower)) & (a <= np.asarray(upper))).astype(float)


def dm_test(loss_a, loss_b, h: int) -> tuple[float, float]:
    """Diebold-Mariano test with the Harvey, Leybourne and Newbold (1997) correction.

    loss_a and loss_b are per-forecast losses for two methods on the same targets.
    A negative statistic means method A has lower loss. Returns (statistic, two-sided p).
    The long-run variance uses autocovariances up to lag h - 1, since h-step errors
    from consecutive origins overlap.
    """
    d = np.asarray(loss_a, dtype=float) - np.asarray(loss_b, dtype=float)
    d = d[np.isfinite(d)]
    n = len(d)
    if n < 3:
        return float("nan"), float("nan")
    dbar = d.mean()
    dc = d - dbar
    gamma = [np.sum(dc[k:] * dc[: n - k]) / n for k in range(h)]
    lrv = gamma[0] + 2 * sum(gamma[1:])
    if lrv <= 0:
        lrv = gamma[0]
    if lrv <= 0:
        return float("nan"), float("nan")
    dm = dbar / np.sqrt(lrv / n)
    corr = np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    stat = float(dm * corr)
    p = float(2 * stats.t.sf(abs(stat), df=n - 1))
    return stat, p


def holm(pvalues) -> np.ndarray:
    """Holm step-down adjustment for a family of p-values (nan entries are left as nan)."""
    p = np.asarray(pvalues, dtype=float)
    out = np.full_like(p, np.nan)
    ok = np.where(np.isfinite(p))[0]
    m = len(ok)
    order = ok[np.argsort(p[ok])]
    running = 0.0
    for rank, idx in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p[idx]))
        out[idx] = running
    return out
