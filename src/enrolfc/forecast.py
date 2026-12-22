"""Final forecasts and the evidence behind them, assembled from the backtest."""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import intervals
from .backtest import (
    _resid_matrix,
    choose_final,
    choose_method,
    reconciled_backtest,
    sequential_selection,
    summarise,
)
from .config import Settings
from .hierarchy import SERIES
from .metrics import covered, dm_test, holm, interval_score
from .reconcile import is_coherent, reconcile


def interval_calibration(pipe: pd.DataFrame, settings: Settings):
    """Model-based versus sequential empirical intervals for the final pipeline.

    pipe is the reconciled backtest of the forecasting policy actually used, with
    model-based bounds already attached. Both kinds are scored on the forecasts
    where an empirical interval exists (enough earlier errors at that horizon).
    """
    errors = pipe[["measure", "series", "h", "origin", "year", "log_error"]]
    seq = intervals.sequential(errors, settings.levels, settings.min_errors)
    seq = seq.rename(
        columns={f"{b}{lv}": f"m_{b}{lv}" for b in ("lo", "hi") for lv in settings.levels}
    )
    both = pipe.merge(seq, on=["measure", "series", "h", "origin"], how="inner")
    both = both.dropna(subset=[f"m_lo{settings.levels[0]}"])
    rows, by_h = [], []
    for lv in settings.levels:
        elo = both["point"] * both[f"m_lo{lv}"]
        ehi = both["point"] * both[f"m_hi{lv}"]
        both[f"ecov{lv}"] = covered(both["actual"], elo, ehi)
        both[f"eis{lv}"] = interval_score(both["actual"], elo, ehi, lv) / both["scale"]
        for kind, cov, isc in (
            ("model-based", f"cov{lv}", f"is{lv}"),
            ("empirical", f"ecov{lv}", f"eis{lv}"),
        ):
            rows.append(
                {
                    "level": lv,
                    "intervals": kind,
                    "n": len(both),
                    "coverage": float(both[cov].mean()),
                    "interval_score": float(both[isc].mean()),
                }
            )
        rows.append(
            {
                "level": lv,
                "intervals": "model-based, all forecasts",
                "n": len(pipe),
                "coverage": float(pipe[f"cov{lv}"].mean()),
                "interval_score": float(pipe[f"is{lv}"].mean()),
            }
        )
        for h, g in both.groupby("h"):
            by_h.append(
                {
                    "level": lv,
                    "h": int(h),
                    "empirical": g[f"ecov{lv}"].mean(),
                    "model_based": g[f"cov{lv}"].mean(),
                    "n": len(g),
                }
            )
    calib = pd.DataFrame(rows)
    calib_h = pd.DataFrame(by_h, columns=["level", "h", "empirical", "model_based", "n"])
    allh = (
        pipe.melt(
            id_vars=["h"], value_vars=[f"cov{lv}" for lv in settings.levels], var_name="lv"
        )
        .assign(level=lambda d: d.lv.str[3:].astype(int))
        .groupby(["level", "h"])["value"]
        .agg(["mean", "size"])
        .reset_index()
        .rename(columns={"mean": "model_based_all", "size": "n_all"})
    )
    calib_h = allh.merge(calib_h, on=["level", "h"], how="left")
    sub = calib[calib.intervals.isin(["model-based", "empirical"])]
    scores = sub.groupby("intervals")["interval_score"].mean().dropna()
    # Without enough history for empirical intervals, keep the model's own.
    best = scores.idxmin() if len(scores) == 2 else "model-based"
    return calib, calib_h, best


COMPARE = ("ets", "arima", "arima_covid", "combo", "drift", "selected", "selected_global")


def dm_against_naive(both: pd.DataFrame, horizons=(1, 3)) -> pd.DataFrame:
    """Each method against the naive forecast, per series; Holm within measure x h x method."""
    naive = both[both.model == "naive"].set_index(["measure", "series", "h", "origin"])["ase"]
    rows = []
    for (measure, series, model), g in both[both.model.isin(COMPARE)].groupby(
        ["measure", "series", "model"]
    ):
        for h in horizons:
            a = g[g.h == h].set_index(["measure", "series", "h", "origin"])["ase"]
            j = pd.concat([a.rename("m"), naive.rename("naive")], axis=1, join="inner").dropna()
            stat, p = dm_test(j["m"], j["naive"], h)
            rows.append(
                {
                    "measure": measure,
                    "series": series,
                    "model": model,
                    "h": h,
                    "n": len(j),
                    "mase_model": j["m"].mean(),
                    "mase_naive": j["naive"].mean(),
                    "dm": stat,
                    "p": p,
                }
            )
    out = pd.DataFrame(rows)
    out["p_holm"] = np.nan
    for _, idx in out.groupby(["measure", "h", "model"]).groups.items():
        out.loc[idx, "p_holm"] = holm(out.loc[idx, "p"].to_numpy())
    return out


def dm_summary(dm: pd.DataFrame, alpha: float = 0.05) -> pd.DataFrame:
    """Count series where a method is significantly better or worse than naive."""
    d = dm.assign(
        better=(dm.p_holm < alpha) & (dm.dm < 0),
        worse=(dm.p_holm < alpha) & (dm.dm > 0),
    )
    return (
        d.groupby(["measure", "model", "h"])
        .agg(series=("series", "size"), better=("better", "sum"), worse=("worse", "sum"))
        .reset_index()
    )


def build(bt: dict[str, pd.DataFrame], settings: Settings) -> dict:
    """Everything the reports need: selections, accuracy tables and final forecasts."""
    fc, resid, final = bt["forecasts"], bt["resid"], bt["final"]

    sel = sequential_selection(fc, "series")
    sel_g = sequential_selection(fc, "measure")
    both = pd.concat(
        [fc, sel.drop(columns="chosen"), sel_g.drop(columns="chosen")], ignore_index=True
    )

    # Reconciliation study on per-series selections, where base forecasts disagree most.
    rec = reconciled_backtest(sel, resid, settings)
    method = choose_method(rec)

    # The policy actually used: one model per measure, then reconciliation.
    pipe = reconciled_backtest(sel_g, resid, settings, methods=(method,))
    calib, calib_h, interval_kind = interval_calibration(pipe, settings)
    mult = intervals.final(pipe[["measure", "series", "h", "origin", "year", "log_error"]],
                           settings.levels)

    choice = choose_final(fc)
    last = int(final["origin"].max())
    out_rows, coherent, base_coherent = [], {}, {}
    for measure in sorted(final.measure.unique()):
        model = choice[measure]
        f = final[(final.measure == measure) & (final.model == model)]
        rows = {s: f[f.series == s].sort_values("h") for s in SERIES}
        base = np.vstack([rows[s]["point"].to_numpy() for s in SERIES])
        e = _resid_matrix(resid, measure, last, {s: model for s in SERIES})
        recd = reconcile(base, method, e)
        coherent[measure] = is_coherent(recd)
        base_coherent[measure] = float(np.max(np.abs(recd / base - 1)))
        for i, s in enumerate(SERIES):
            r = rows[s].reset_index(drop=True)
            for j in range(base.shape[1]):
                h = j + 1
                ratio = recd[i, j] / base[i, j]
                row = {
                    "measure": measure,
                    "series": s,
                    "year": last + h,
                    "h": h,
                    "model": model,
                    "spec": r.loc[j, "spec"],
                    "base": base[i, j],
                    "point": recd[i, j],
                }
                m = mult[(mult.measure == measure) & (mult.series == s) & (mult.h == h)]
                for lv in settings.levels:
                    if interval_kind == "empirical" and not m.empty:
                        row[f"lo{lv}"] = recd[i, j] * m[f"lo{lv}"].iloc[0]
                        row[f"hi{lv}"] = recd[i, j] * m[f"hi{lv}"].iloc[0]
                    else:
                        row[f"lo{lv}"] = r.loc[j, f"lo{lv}"] * ratio
                        row[f"hi{lv}"] = r.loc[j, f"hi{lv}"] * ratio
                out_rows.append(row)
    forecasts = pd.DataFrame(out_rows)

    dm = dm_against_naive(both)

    sens = final[final.model.isin(["arima", "arima_covid"]) & (final.h == settings.horizon)]
    sens = sens.pivot_table(index=["measure", "series"], columns="model", values="point")
    sens = sens.reset_index()
    sens["difference_pct"] = 100 * (sens["arima_covid"] / sens["arima"] - 1)

    def counts(df):
        return (
            df.drop_duplicates(["measure", "series", "origin"])
            .groupby(["measure", "chosen"])
            .size()
            .rename("series_origins")
            .reset_index()
        )

    pipe_acc = summarise(pipe, ["measure"], settings.levels)

    return {
        "method": method,
        "choice": choice,
        "interval_kind": interval_kind,
        "forecasts": forecasts,
        "coherent": coherent,
        "reconciliation_shift": base_coherent,
        "accuracy": summarise(both, ["measure", "model"], settings.levels),
        "accuracy_no_covid": summarise(both[~both.covid_target], ["measure", "model"],
                                       settings.levels),
        "accuracy_by_h": summarise(both, ["measure", "model", "h"], settings.levels),
        "accuracy_by_series": summarise(both, ["measure", "series", "model"], settings.levels),
        "reconciliation": summarise(rec, ["measure", "method"], ()),
        "reconciliation_by_series": summarise(rec, ["measure", "series", "method"], ()),
        "pipeline": pipe_acc,
        "calibration": calib,
        "calibration_by_h": calib_h,
        "dm": dm,
        "dm_summary": dm_summary(dm),
        "covid_sensitivity": sens,
        "chosen_series": counts(sel),
        "chosen_global": counts(sel_g),
        "n_origins": int(fc.origin.nunique()),
        "origins": (int(fc.origin.min()), int(fc.origin.max())),
        "last_year": last,
    }
