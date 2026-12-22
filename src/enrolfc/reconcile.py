"""Forecast reconciliation: make forecasts add up across the hierarchy.

Each series is forecast on its own, so the forecasts for domestic and international
need not sum to the forecast for the total. Reconciliation maps the nine base
forecasts y_hat to coherent ones y_tilde = S G y_hat, with

    G = (S' W^-1 S)^-1 S' W^-1.

The choice of W gives the methods compared here:
  bottom_up  G picks the bottom-level forecasts and ignores the aggregates
  ols        W = I (Hyndman et al., 2011)
  wls        W = diag(S 1), structural scaling by the number of bottom series
  mint       W = shrinkage estimate of the one-step error covariance
             (Wickramasuriya, Athanasopoulos and Hyndman, 2019)
"""

from __future__ import annotations

import numpy as np

from .hierarchy import BOTTOM, summing_matrix

METHODS = ("bottom_up", "ols", "wls", "mint")


def shrink_covariance(e: np.ndarray) -> tuple[np.ndarray, float]:
    """Shrink the sample covariance towards its diagonal (Schafer and Strimmer, 2005).

    e is an n x m matrix of residuals. Returns the shrunk covariance and the
    estimated shrinkage intensity lambda in [0, 1].
    """
    e = np.asarray(e, dtype=float)
    n = e.shape[0]
    cov = e.T @ e / n
    sd = np.sqrt(np.diag(cov))
    xs = e / sd
    corr = cov / np.outer(sd, sd)
    v = (1 / (n * (n - 1))) * ((xs**2).T @ (xs**2) - (xs.T @ xs) ** 2 / n)
    np.fill_diagonal(v, 0.0)
    d = (corr - np.eye(len(sd))) ** 2
    np.fill_diagonal(d, 0.0)
    lam = float(np.clip(v.sum() / d.sum(), 0, 1)) if d.sum() > 0 else 1.0
    w = lam * np.diag(np.diag(cov)) + (1 - lam) * cov
    return w, lam


def g_matrix(method: str, s: np.ndarray, resid: np.ndarray | None = None) -> np.ndarray:
    """The m x n mapping G for a reconciliation method."""
    n, m = s.shape
    if method == "bottom_up":
        return np.hstack([np.zeros((m, n - m)), np.eye(m)])
    if method == "ols":
        w_inv = np.eye(n)
    elif method == "wls":
        w_inv = np.diag(1 / s.sum(axis=1))
    elif method == "mint":
        if resid is None:
            raise ValueError("mint needs in-sample residuals")
        w, _ = shrink_covariance(resid)
        w_inv = np.linalg.inv(w)
    else:
        raise ValueError(f"unknown method {method}")
    return np.linalg.solve(s.T @ w_inv @ s, s.T @ w_inv)


def reconcile(base: np.ndarray, method: str, resid: np.ndarray | None = None) -> np.ndarray:
    """Reconcile base forecasts (n series x h horizons). Returns the same shape."""
    s = summing_matrix()
    if base.shape[0] != s.shape[0]:
        raise ValueError(f"expected {s.shape[0]} series, got {base.shape[0]}")
    g = g_matrix(method, s, resid)
    return s @ g @ base


def is_coherent(values: np.ndarray, tol: float = 1e-6) -> bool:
    """True if every aggregate equals the sum of its bottom series (n series x h)."""
    s = summing_matrix()
    m = len(BOTTOM)
    return bool(np.allclose(s @ values[-m:], values, atol=tol, rtol=0))
