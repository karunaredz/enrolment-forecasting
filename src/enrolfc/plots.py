"""Figures for the reports. Plain, labelled, and readable in greyscale."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from .hierarchy import LABELS, aggregate  # noqa: E402

BLUE, ORANGE, GREY = "#2b6cb0", "#c05621", "#718096"
MEASURE_LABEL = {"headcount": "Students (headcount)", "efts": "EFTS"}
SHORT_MODEL = {
    "naive": "Naive",
    "drift": "Drift",
    "ets": "ETS",
    "arima": "ARIMA",
    "arima_covid": "ARIMA, 2020-22 missing",
    "combo": "Combination",
    "selected": "Selection per series",
    "selected_global": "Selection per measure",
}


def _style(ax, title, ylabel):
    ax.set_title(title, loc="left", fontsize=11)
    ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)


def _shade(ax, covid_years):
    ax.axvspan(min(covid_years) - 0.5, max(covid_years) + 0.5, color=GREY, alpha=0.12, lw=0)


def history(panel, covid_years, path: Path):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharex=True)
    for ax, (measure, bottom) in zip(axes, panel.items(), strict=True):
        full = aggregate(bottom) / 1000
        ax.plot(full.index, full.domestic, color=BLUE, lw=2, label="Domestic")
        ax.plot(full.index, full.international, color=ORANGE, lw=2, label="International")
        _shade(ax, covid_years)
        _style(ax, MEASURE_LABEL[measure], "Thousands")
    axes[0].legend(frameon=False)
    fig.text(0.01, 0.01, "Shaded: 2020 to 2022. Source: Ministry of Education.", fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def participation(part: pd.DataFrame, path: Path):
    fig, ax = plt.subplots(figsize=(8, 4.2))
    styles = ["-", "--", "-.", ":", (0, (5, 1))]
    groups = ["Under 18 years", "18-19 years", "20-24 years", "25-39 years", "40 years & over"]
    for g, ls in zip(groups, styles, strict=True):
        d = part[part.age_group == g]
        ax.plot(d.year, 100 * d.rate, ls=ls, lw=2, label=g)
    _style(ax, "Domestic participation at tertiary providers, by age", "% of age group enrolled")
    ax.legend(frameon=False, ncol=2, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def mase_by_h(acc_h: pd.DataFrame, path: Path):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for ax, measure in zip(axes, ["headcount", "efts"], strict=True):
        d = acc_h[acc_h.measure == measure]
        for model, g in d.groupby("model"):
            bold = model in ("selected", "naive")
            ax.plot(g.h, g.mase, marker="o", lw=2.5 if bold else 1.2,
                    label=SHORT_MODEL.get(model, model),
                    color="black" if model == "naive" else None)
        _style(ax, MEASURE_LABEL[measure], "MASE (lower is better)")
        ax.set_xlabel("Forecast horizon (years)")
        ax.set_xticks(range(1, int(d.h.max()) + 1))
    axes[1].legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def coverage_by_h(calib_h: pd.DataFrame, path: Path):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for ax, lv in zip(axes, sorted(calib_h.level.unique()), strict=True):
        d = calib_h[calib_h.level == lv]
        ax.plot(d.h, 100 * d.empirical, marker="o", color=BLUE, lw=2, label="Empirical")
        ax.plot(d.h, 100 * d.model_based, marker="s", color=ORANGE, lw=2, label="Model-based")
        ax.axhline(lv, color="black", lw=1, ls="--")
        _style(ax, f"{lv}% intervals", "Coverage (%)")
        ax.set_xlabel("Forecast horizon (years)")
        ax.set_xticks(sorted(d.h.unique()))
        ax.set_ylim(0, 100)
    axes[0].legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def forecast_fan(panel, forecasts: pd.DataFrame, measure: str, covid_years, path: Path):
    full = aggregate(panel[measure]) / 1000
    f = forecasts[forecasts.measure == measure]
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8))
    for ax, s in zip(axes, ["total", "domestic", "international"], strict=True):
        g = f[f.series == s].sort_values("year")
        last = full.index.max()
        ax.plot(full.index, full[s], color="black", lw=1.8)
        x = [last] + g.year.tolist()
        y0 = full.loc[last, s]
        ax.fill_between(x, [y0] + (g.lo95 / 1000).tolist(), [y0] + (g.hi95 / 1000).tolist(),
                        color=BLUE, alpha=0.15, lw=0, label="95%")
        ax.fill_between(x, [y0] + (g.lo80 / 1000).tolist(), [y0] + (g.hi80 / 1000).tolist(),
                        color=BLUE, alpha=0.3, lw=0, label="80%")
        ax.plot(x, [y0] + (g.point / 1000).tolist(), color=BLUE, lw=2, label="Forecast")
        _shade(ax, covid_years)
        _style(ax, LABELS[s], "Thousands" if s == "total" else "")
    axes[0].legend(frameon=False, fontsize=8, loc="upper right")
    fig.suptitle(f"{MEASURE_LABEL[measure]}: history and coherent forecasts", x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
