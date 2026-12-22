"""Candidate forecasting models, all fitted on the log scale.

Logs keep forecasts positive and make proportional change additive, which suits
counts that grow and shrink in percentage terms. A back-transformed point forecast,
exp(mean of log), is the forecast median rather than the mean; for planning the
median is the more natural central value, and the reports say so.

Every model returns the same ForecastResult, so the backtest can treat them alike.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy import stats

LEVELS = (80, 95)
MODELS = ("naive", "drift", "ets", "arima", "arima_covid", "combo")


@dataclass
class ForecastResult:
    name: str
    spec: str
    point: np.ndarray  # forecast median on the original scale, length h
    lower: dict[int, np.ndarray]
    upper: dict[int, np.ndarray]
    resid: np.ndarray  # in-sample one-step errors on the original scale (nan where undefined)
    log_point: np.ndarray = field(repr=False, default=None)
    log_lower: dict[int, np.ndarray] = field(repr=False, default=None)
    log_upper: dict[int, np.ndarray] = field(repr=False, default=None)


def _z(level: int) -> float:
    return float(stats.norm.ppf(0.5 + level / 200))


def _from_log(name, spec, mu, se, y, fitted_log, levels=LEVELS) -> ForecastResult:
    lo = {lv: mu - _z(lv) * se for lv in levels}
    hi = {lv: mu + _z(lv) * se for lv in levels}
    return _pack(name, spec, mu, lo, hi, y, fitted_log)


def _pack(name, spec, mu, lo, hi, y, fitted_log) -> ForecastResult:
    resid = y - np.exp(fitted_log)
    return ForecastResult(
        name=name,
        spec=spec,
        point=np.exp(mu),
        lower={k: np.exp(v) for k, v in lo.items()},
        upper={k: np.exp(v) for k, v in hi.items()},
        resid=resid,
        log_point=mu,
        log_lower=lo,
        log_upper=hi,
    )


def naive(y: np.ndarray, h: int) -> ForecastResult:
    """Random walk: next year equals this year."""
    z = np.log(y)
    d = np.diff(z)
    sigma = np.sqrt(np.mean(d**2))
    k = np.arange(1, h + 1)
    mu = np.full(h, z[-1])
    fitted = np.concatenate([[np.nan], z[:-1]])
    return _from_log("naive", "random walk", mu, sigma * np.sqrt(k), y, fitted)


def drift(y: np.ndarray, h: int) -> ForecastResult:
    """Random walk with drift: the average log change carries on."""
    z = np.log(y)
    n = len(z)
    d = np.diff(z)
    c = (z[-1] - z[0]) / (n - 1)
    sigma = np.sqrt(np.sum((d - c) ** 2) / max(n - 2, 1))
    k = np.arange(1, h + 1)
    mu = z[-1] + c * k
    se = sigma * np.sqrt(k * (1 + k / (n - 1)))
    fitted = np.concatenate([[np.nan], z[:-1] + c])
    return _from_log("drift", f"drift {c:+.4f}/yr", mu, se, y, fitted)


_ETS_SPECS = (("ANN", None, False), ("AAN", "add", False), ("AAdN", "add", True))


def ets(y: np.ndarray, h: int, levels=LEVELS) -> ForecastResult:
    """Exponential smoothing in state-space form; level, trend or damped trend by AICc."""
    from statsmodels.tsa.exponential_smoothing.ets import ETSModel

    # statsmodels needs a pandas Series here for its prediction summaries.
    z = pd.Series(np.log(y))
    best = None
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for label, trend, damped in _ETS_SPECS:
            try:
                res = ETSModel(z, error="add", trend=trend, damped_trend=damped).fit(disp=False)
            except Exception:  # noqa: BLE001 - a failed fit just drops out of the comparison
                continue
            if not np.isfinite(res.aicc):
                continue
            if best is None or res.aicc < best[1].aicc:
                best = (label, res)
        if best is None:
            raise RuntimeError("no ETS model could be fitted")
        label, res = best
        n = len(z)
        lo, hi = {}, {}
        mu = None
        for lv in levels:
            frame = res.get_prediction(start=n, end=n + h - 1).summary_frame(alpha=1 - lv / 100)
            mu = frame["mean"].to_numpy()
            lo[lv] = frame["pi_lower"].to_numpy()
            hi[lv] = frame["pi_upper"].to_numpy()
    return _pack("ets", label, mu, lo, hi, y, np.asarray(res.fittedvalues))


_ARIMA_ORDERS = [(p, 1, q) for p in (0, 1) for q in (0, 1)]


def arima(
    y: np.ndarray,
    h: int,
    years: np.ndarray | None = None,
    missing_years: tuple[int, ...] = (),
    name: str = "arima",
    levels=LEVELS,
) -> ForecastResult:
    """ARIMA(p,1,q) with or without drift, chosen by AICc.

    Years in missing_years are set to missing before fitting. The Kalman filter then
    skips them, so the model learns its dynamics from ordinary years only.
    """
    from statsmodels.tsa.arima.model import ARIMA

    z = np.log(y).astype(float)
    if missing_years and years is not None:
        mask = np.isin(years, missing_years)
        if (~mask).sum() < 5:
            raise ValueError("too few observed years after masking")
        z = z.copy()
        z[mask] = np.nan
    best = None
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for order in _ARIMA_ORDERS:
            for trend in ("n", "t"):
                try:
                    res = ARIMA(z, order=order, trend=trend).fit()
                except Exception:  # noqa: BLE001
                    continue
                if not np.isfinite(res.aicc):
                    continue
                if best is None or res.aicc < best[2].aicc:
                    best = (order, trend, res)
        if best is None:
            raise RuntimeError("no ARIMA model could be fitted")
        order, trend, res = best
        fc = res.get_forecast(h)
        mu = np.asarray(fc.predicted_mean)
        lo, hi = {}, {}
        for lv in levels:
            ci = np.asarray(fc.conf_int(alpha=1 - lv / 100))
            lo[lv], hi[lv] = ci[:, 0], ci[:, 1]
        fitted = np.asarray(res.fittedvalues, dtype=float)
        fitted[0] = np.nan  # the first fitted value is the diffuse prior, not a forecast
        fitted[np.isnan(z)] = np.nan
    spec = f"ARIMA{order}" + (" with drift" if trend == "t" else "")
    return _pack(name, spec, mu, lo, hi, y, fitted)


def combo(parts: list[ForecastResult], y: np.ndarray) -> ForecastResult:
    """Equal-weight combination on the log scale; interval bounds averaged likewise."""
    mu = np.mean([p.log_point for p in parts], axis=0)
    lo = {lv: np.mean([p.log_lower[lv] for p in parts], axis=0) for lv in parts[0].log_lower}
    hi = {lv: np.mean([p.log_upper[lv] for p in parts], axis=0) for lv in parts[0].log_upper}
    fitted = np.log(np.nanmean([y - p.resid for p in parts], axis=0))
    spec = "mean of " + ", ".join(p.name for p in parts)
    return _pack("combo", spec, mu, lo, hi, y, fitted)


def fit_all(
    y: np.ndarray,
    years: np.ndarray,
    h: int,
    covid_years: tuple[int, ...] = (),
    models: tuple[str, ...] = MODELS,
) -> dict[str, ForecastResult]:
    """Fit every requested candidate on one training window."""
    y = np.asarray(y, dtype=float)
    years = np.asarray(years)
    out: dict[str, ForecastResult] = {}
    if "naive" in models:
        out["naive"] = naive(y, h)
    if "drift" in models or "combo" in models:
        out["drift"] = drift(y, h)
    if "ets" in models or "combo" in models:
        out["ets"] = ets(y, h)
    if "arima" in models or "combo" in models:
        out["arima"] = arima(y, h)
    if "arima_covid" in models:
        if np.isin(years, covid_years).any():
            out["arima_covid"] = arima(y, h, years, covid_years, name="arima_covid")
        else:
            a = out.get("arima") or arima(y, h)
            out["arima_covid"] = ForecastResult(**{**a.__dict__, "name": "arima_covid"})
    if "combo" in models:
        out["combo"] = combo([out["ets"], out["arima"], out["drift"]], y)
    return {k: v for k, v in out.items() if k in models}
