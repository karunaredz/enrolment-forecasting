"""Rolling-origin evaluation (Tashman, 2000).

For each origin year t from first_origin to the second-last year, every model is
fitted to data up to t and forecasts t+1 to t+h. Comparing those forecasts with what
happened gives up to 17 origins per series and horizon, which is the only honest
evidence of how well each method would have done in real use.

Three layers are evaluated, each using only information available at the origin:
  1. base models, one series at a time;
  2. sequential model selection: at each origin, pick the model with the lowest
     scaled error on forecasts already scored by then;
  3. reconciliation of the selected base forecasts across the hierarchy.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from .config import Settings
from .hierarchy import SERIES, aggregate
from .metrics import covered, interval_score, mase_scale
from .models import MODELS, fit_all
from .reconcile import METHODS, reconcile


def _one_series(measure, series, years, y, settings: Settings, models):
    rows, resid_rows, final_rows = [], [], []
    last = int(years[-1])
    for origin in range(settings.first_origin, last + 1):
        train = years <= origin
        yt, yrs = y[train], years[train]
        fits = fit_all(yt, yrs, settings.horizon, settings.covid_years, models)
        scale = mase_scale(yt)
        for name, f in fits.items():
            for k in range(1, settings.horizon + 1):
                row = {
                    "measure": measure,
                    "series": series,
                    "model": name,
                    "spec": f.spec,
                    "origin": origin,
                    "h": k,
                    "year": origin + k,
                    "point": float(f.point[k - 1]),
                    "scale": scale,
                }
                for lv in settings.levels:
                    row[f"lo{lv}"] = float(f.lower[lv][k - 1])
                    row[f"hi{lv}"] = float(f.upper[lv][k - 1])
                if origin == last:
                    final_rows.append(row)
                elif origin + k <= last:
                    row["actual"] = float(y[years == origin + k][0])
                    rows.append(row)
            for yr, r in zip(yrs, f.resid, strict=True):
                resid_rows.append((measure, series, name, origin, int(yr), float(r)))
    return rows, resid_rows, final_rows


def run(
    panel: dict[str, pd.DataFrame],
    settings: Settings,
    models: tuple[str, ...] = MODELS,
    n_jobs: int = -1,
) -> dict[str, pd.DataFrame]:
    """Fit every model at every origin. panel maps measure -> bottom-level frame."""
    jobs = []
    for measure, bottom in panel.items():
        full = aggregate(bottom)
        years = full.index.to_numpy()
        for series in SERIES:
            jobs.append((measure, series, years, full[series].to_numpy(), settings, models))
    results = Parallel(n_jobs=n_jobs)(delayed(_one_series)(*j) for j in jobs)
    rows = [r for res in results for r in res[0]]
    resid = [r for res in results for r in res[1]]
    final = [r for res in results for r in res[2]]
    cols = ["measure", "series", "model", "origin", "year", "resid"]
    resid_df = pd.DataFrame(resid, columns=cols)
    return {
        "forecasts": score(pd.DataFrame(rows), settings),
        "resid": resid_df,
        "final": pd.DataFrame(final),
    }


def score(df: pd.DataFrame, settings: Settings) -> pd.DataFrame:
    """Add per-forecast accuracy and calibration columns."""
    df = df.copy()
    df["ase"] = (df["actual"] - df["point"]).abs() / df["scale"]
    df["ape"] = (df["actual"] - df["point"]).abs() / df["actual"]
    df["log_error"] = np.log(df["actual"]) - np.log(df["point"])
    df["covid_target"] = df["year"].isin(settings.covid_years)
    for lv in settings.levels:
        if f"lo{lv}" in df:
            df[f"cov{lv}"] = covered(df["actual"], df[f"lo{lv}"], df[f"hi{lv}"])
            df[f"is{lv}"] = (
                interval_score(df["actual"], df[f"lo{lv}"], df[f"hi{lv}"], lv) / df["scale"]
            )
    return df


def summarise(df: pd.DataFrame, by: list[str], levels=(80, 95)) -> pd.DataFrame:
    """Mean scaled error (MASE), MAPE, coverage and scaled interval score."""
    agg = {"mase": ("ase", "mean"), "mape": ("ape", "mean"), "n": ("ase", "size")}
    for lv in levels:
        if f"cov{lv}" in df:
            agg[f"cov{lv}"] = (f"cov{lv}", "mean")
            agg[f"is{lv}"] = (f"is{lv}", "mean")
    return df.groupby(by).agg(**agg).reset_index()


def sequential_selection(df: pd.DataFrame, scope: str = "series", default: str = "naive"):
    """At each origin, choose the model with the lowest MASE on forecasts scored by then.

    scope="series" chooses separately for each series; scope="measure" makes one
    choice for all nine series of a measure. Only forecasts whose target year is at
    or before the origin count, so the choice never uses an outcome unknown then.
    """
    keys = ["measure", "series"] if scope == "series" else ["measure"]
    label = "selected" if scope == "series" else "selected_global"
    out = []
    for _, g in df.groupby(keys):
        for origin in sorted(g["origin"].unique()):
            past = g[g["year"] <= origin]
            if past.empty:
                chosen = default
            else:
                chosen = past.groupby("model")["ase"].mean().idxmin()
            cur = g[(g["origin"] == origin) & (g["model"] == chosen)].copy()
            cur["chosen"] = chosen
            cur["model"] = label
            out.append(cur)
    return pd.concat(out, ignore_index=True)


def choose_final(df: pd.DataFrame) -> dict[str, str]:
    """One model per measure: the lowest MASE over all series, horizons and origins."""
    m = df.groupby(["measure", "model"])["ase"].mean().reset_index()
    best = m.loc[m.groupby("measure")["ase"].idxmin()]
    return {r.measure: r.model for r in best.itertuples()}


def _resid_matrix(resid: pd.DataFrame, measure, origin, choice: dict) -> np.ndarray:
    cols = []
    for series in SERIES:
        r = resid[
            (resid.measure == measure)
            & (resid.series == series)
            & (resid.origin == origin)
            & (resid.model == choice[series])
        ].set_index("year")["resid"]
        cols.append(r.rename(series))
    m = pd.concat(cols, axis=1).dropna()
    return m.to_numpy()


def reconciled_backtest(
    selected: pd.DataFrame,
    resid: pd.DataFrame,
    settings: Settings,
    methods: tuple[str, ...] = ("base",) + METHODS,
) -> pd.DataFrame:
    """Reconcile the sequentially selected base forecasts at every origin.

    Each reconciled forecast keeps its base model's interval, moved with the point:
    bounds are multiplied by reconciled / base. Reconciliation shifts the centre;
    the base model still describes the relative spread.
    """
    out = []
    for (measure, origin), g in selected.groupby(["measure", "origin"]):
        choice = g.drop_duplicates("series").set_index("series")["chosen"].to_dict()
        e = _resid_matrix(resid, measure, origin, choice)
        piv = g.pivot(index="series", columns="h", values="point").loc[list(SERIES)]
        base = piv.to_numpy()
        meta = g.drop_duplicates(["series", "h"]).set_index(["series", "h"])
        for method in methods:
            rec = base if method == "base" else reconcile(base, method, e)
            for i, series in enumerate(SERIES):
                for j, h in enumerate(piv.columns):
                    m = meta.loc[(series, h)]
                    ratio = rec[i, j] / base[i, j]
                    row = {
                        "measure": measure,
                        "series": series,
                        "method": method,
                        "origin": origin,
                        "h": int(h),
                        "year": int(m["year"]),
                        "actual": float(m["actual"]),
                        "point": float(rec[i, j]),
                        "scale": float(m["scale"]),
                    }
                    for lv in settings.levels:
                        row[f"lo{lv}"] = float(m[f"lo{lv}"] * ratio)
                        row[f"hi{lv}"] = float(m[f"hi{lv}"] * ratio)
                    out.append(row)
    return score(pd.DataFrame(out), settings)


def choose_method(rec: pd.DataFrame) -> str:
    """Reconciliation method with the lowest MASE averaged over all series and horizons."""
    m = rec[rec.method != "base"].groupby("method")["ase"].mean()
    return str(m.idxmin())
