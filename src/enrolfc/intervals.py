"""Empirical prediction intervals from past forecast errors.

Model-based intervals assume the model is right. With 10 to 27 annual points and
policy shocks the data never warned about, that assumption fails, and the backtest
shows the intervals are too narrow. An empirical interval instead takes the spread
of the model's own past h-step errors (Williams and Goodman, 1971):

    interval = point forecast x exp(quantiles of past log errors at horizon h).

To check calibration honestly, the interval at each origin uses only errors whose
target year is already known at that origin, so no future information leaks in.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def _bounds(levels):
    return {lv: ((100 - lv) / 200, 1 - (100 - lv) / 200) for lv in levels}


def sequential(errors: pd.DataFrame, levels, min_errors: int) -> pd.DataFrame:
    """Empirical interval multipliers at each origin, from earlier errors only.

    errors has columns: group keys ('measure', 'series', 'h'), 'origin', 'year' and
    'log_error'. Returns one row per (measure, series, h, origin) with columns
    lo{lv} and hi{lv} holding multipliers exp(quantile), nan when too few errors.
    """
    rows = []
    for (measure, series, h), g in errors.groupby(["measure", "series", "h"]):
        g = g.sort_values("origin")
        for origin in g["origin"].unique():
            past = g.loc[g["year"] <= origin, "log_error"].to_numpy()
            row = {"measure": measure, "series": series, "h": h, "origin": origin, "n": len(past)}
            for lv, (ql, qh) in _bounds(levels).items():
                if len(past) >= min_errors:
                    row[f"lo{lv}"] = float(np.exp(np.quantile(past, ql)))
                    row[f"hi{lv}"] = float(np.exp(np.quantile(past, qh)))
                else:
                    row[f"lo{lv}"] = row[f"hi{lv}"] = np.nan
            rows.append(row)
    return pd.DataFrame(rows)


def final(errors: pd.DataFrame, levels) -> pd.DataFrame:
    """Multipliers from all backtest errors, for the forecasts from the last year."""
    rows = []
    for (measure, series, h), g in errors.groupby(["measure", "series", "h"]):
        e = g["log_error"].to_numpy()
        row = {"measure": measure, "series": series, "h": h, "n": len(e)}
        for lv, (ql, qh) in _bounds(levels).items():
            row[f"lo{lv}"] = float(np.exp(np.quantile(e, ql)))
            row[f"hi{lv}"] = float(np.exp(np.quantile(e, qh)))
        rows.append(row)
    return pd.DataFrame(rows)
