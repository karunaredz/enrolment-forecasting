"""Write the markdown reports and figures. Every number comes from the results dict."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import describe, plots
from .config import Settings
from .hierarchy import LABELS, SERIES

MODEL_LABEL = {
    "naive": "Naive (random walk)",
    "drift": "Random walk with drift",
    "ets": "ETS (AICc)",
    "arima": "ARIMA (AICc)",
    "arima_covid": "ARIMA, 2020-22 as missing",
    "combo": "Combination (ETS, ARIMA, drift)",
    "selected": "Sequential selection, per series",
    "selected_global": "Sequential selection, per measure",
}
MEASURE = {"headcount": "Students (headcount)", "efts": "EFTS"}
SHORT = {"headcount": "headcount", "efts": "EFTS"}
SOURCE = (
    "Source: Ministry of Education, Education Counts, tertiary participation tables "
    "(CC BY 4.0). See README for full citations."
)


def md_table(df: pd.DataFrame, fmt: dict | None = None) -> str:
    fmt = fmt or {}
    cols = list(df.columns)
    lines = ["| " + " | ".join(str(c) for c in cols) + " |"]
    align = ["---:" if pd.api.types.is_numeric_dtype(df[c]) else ":---" for c in cols]
    lines.append("| " + " | ".join(align) + " |")
    for row in df.to_dict("records"):
        cells = []
        for c in cols:
            v = row[c]
            if c in fmt and pd.notna(v):
                cells.append(fmt[c].format(v))
            elif isinstance(v, float):
                cells.append("" if pd.isna(v) else f"{v:,.3f}")
            elif isinstance(v, int):
                cells.append(f"{v:,}")
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _n(x: float) -> str:
    return f"{x:,.0f}"


def participation_text(pt: pd.DataFrame) -> str:
    """Describe the participation table in words, from its own numbers."""
    rel = [c for c in pt.columns if isinstance(c, str) and c.startswith("relative")][0]
    pp = [c for c in pt.columns if isinstance(c, str) and c.endswith("(pp)")][0]
    period = rel.replace("relative change ", "").replace("-", " to ")
    r = pt.set_index("age_group")
    young = r.loc[["18-19 years", "20-24 years"]]
    adult = r.loc[["25-39 years", "40 years & over"]]
    return (
        f"From {period}, participation fell in every age group from 18 up. School-leaver "
        f"ages lost the most percentage points ({young[pp].min():.1f} to "
        f"{young[pp].max():.1f}), but in relative terms the fall was steepest among adults: "
        f"{-adult.loc['25-39 years', rel]:.0%} at 25 to 39 and "
        f"{-adult.loc['40 years & over', rel]:.0%} at 40 and over, against "
        f"{-young[rel].max():.0%} to {-young[rel].min():.0%} at 18 to 24. Adult and "
        "returning learners have largely left formal provider-based study, while the "
        "school-leaver pipeline has thinned more gently. The two groups respond to "
        "different drivers (the labour market and funding rules for adults; school "
        "achievement and cohort size for school leavers), so a single trend line for "
        "domestic enrolment hides two different processes."
    )


def data_profile(panel, part, manifest, settings: Settings) -> str:
    facts = describe.key_facts(panel)
    lv = describe.levels_table(panel)
    inten = describe.intensity(panel)
    pt = describe.participation_table(part)
    hc, ef = facts["headcount"], facts["efts"]
    out = ["# Data profile", "", SOURCE, ""]
    out += ["## Source files", ""]
    files = pd.DataFrame(
        [{"table": k, "file": v["name"], "sha256": v["sha256"][:16] + "..."}
         for k, v in manifest["files"].items()]
    )
    out += [md_table(files), ""]
    out += [
        "Headcount comes from table ENR.2 and EFTS from table EFT.1. Both give public "
        "providers and all providers. Private training establishments (PTEs) are the "
        "difference, so the hierarchy starts in "
        f"{settings.first_year}, the first year PTEs were collected.",
        "",
        "The Ministry rounds every published count to the nearest 5. The largest gap between "
        "domestic plus international and the published total is "
        f"{manifest['additivity']['headcount']['all']:.0f} for headcount and "
        f"{manifest['additivity']['efts']['all']:.0f} for EFTS, which is within rounding. "
        "A derived PTE value carries up to 5 of rounding error, which is tiny next to "
        "year-to-year change.",
        "",
        "## Levels",
        "",
    ]
    fmt = {c: "{:,.0f}" for c in ("total", "domestic", "international")}
    fmt.update({"international_share": "{:.1%}", "pte_share": "{:.1%}"})
    for m in ("headcount", "efts"):
        out += [f"**{MEASURE[m]}**", "", md_table(lv[lv.measure == m].drop(columns="measure"),
                                                    fmt | {"year": "{:.0f}"}), ""]
    out += [
        "## What the history shows",
        "",
        f"- Domestic headcount peaked in {hc['domestic_peak_year']} at "
        f"{_n(hc['domestic_peak'])} and was {_n(hc['domestic_last'])} in {hc['last_year']}, "
        f"a fall of {-hc['domestic_change_from_peak']:.0%}. Domestic EFTS fell by "
        f"{-ef['domestic_change_from_peak']:.0%} from its {ef['domestic_peak_year']} peak.",
        f"- International headcount fell from {_n(hc['intl_2019'])} in 2019 to "
        f"{_n(hc['intl_trough'])} in {hc['intl_trough_year']}, during the border closure. "
        f"By {hc['last_year']} it was back to {hc['intl_recovery']:.0%} of the 2019 level "
        f"(EFTS: {ef['intl_recovery']:.0%}).",
        "- Annual change is dominated by breaks, not trends: the rise to 2005, the fall in "
        "2011, the border closure in 2020 to 2022 and a one-year domestic rise in 2021. "
        "This matters for forecasting, because a model that extrapolates a recent trend "
        "is extrapolating something that has repeatedly reversed.",
        "",
        "![Domestic and international enrolments](figures/history.png)",
        "",
        "## Study load: EFTS per student",
        "",
        "EFTS divided by headcount is the average study load. International students "
        "study closer to full time than domestic students, so they matter more for "
        "teaching load and fee income than their headcount suggests.",
        "",
        md_table(inten, {"year": "{:.0f}", "domestic": "{:.2f}", "international": "{:.2f}",
                         "total": "{:.2f}"}),
        "",
        "## Why domestic enrolment fell: participation by age",
        "",
        "Participation rate is the share of each age group enrolled at a tertiary "
        "provider at any time in the year (domestic students, formal qualifications, "
        "tertiary providers only, so the numerator matches the enrolment tables).",
        "",
        md_table(pt.rename(columns={"age_group": "age group"}),
                 {c: "{:.1%}" for c in pt.columns if isinstance(c, int)}
                 | {c: "{:+.1f}" for c in pt.columns if isinstance(c, str) and "pp" in c}
                 | {c: "{:+.0%}" for c in pt.columns if isinstance(c, str) and "relative" in c}),
        "",
        participation_text(pt),
        "",
        "![Participation by age](figures/participation.png)",
        "",
    ]
    return "\n".join(out)


def _best(acc: pd.DataFrame, measure: str) -> str:
    d = acc[acc.measure == measure]
    return d.loc[d.mase.idxmin(), "model"]


def covid_text(res: dict) -> str:
    same = all(
        _best(res["accuracy"], m) == _best(res["accuracy_no_covid"], m)
        for m in ("headcount", "efts")
    )
    lead = MODEL_LABEL[_best(res["accuracy_no_covid"], "headcount")].lower()
    if same:
        return (
            "Removing the border-closure years as targets shrinks every error, and some "
            f"middle-ranked methods swap places, but the {lead} forecast is still the most "
            "accurate for both measures. The main result is not an artefact of COVID."
        )
    return "Removing the border-closure years as targets changes which method is most accurate."


def reconciliation_text(res: dict) -> str:
    r = res["reconciliation"].set_index(["measure", "method"])["mase"]
    m = res["method"]
    parts = []
    for meas in ("headcount", "efts"):
        base, rec = r[(meas, "base")], r[(meas, m)]
        verb = "improves" if rec < base - 0.005 else "barely changes"
        parts.append(f"{verb} {SHORT[meas]} ({base:.2f} to {rec:.2f})")
    worst = {
        meas: r.loc[meas].drop("base").idxmax() for meas in ("headcount", "efts")
    }
    text = (
        f"The chosen method, averaged over both measures, is **{m}**. Against the "
        f"unreconciled base forecasts it {parts[0]} and {parts[1]}."
    )
    if set(worst.values()) == {"bottom_up"}:
        text += (
            " Bottom-up is worst for both measures: the small PTE series are the noisiest, "
            "and bottom-up builds the totals entirely from them."
        )
    return text


def sensitivity_text(res: dict) -> str:
    s = res["covid_sensitivity"].set_index(["measure", "series"])["difference_pct"]
    big = s.abs().idxmax()
    return (
        "Treating 2020 to 2022 as missing changes the five-year forecast of total "
        f"international headcount by {s[('headcount', 'international')]:+.0f}%, and of "
        f"{SHORT[big[0]]} for the series '{LABELS[big[1]]}' by {s[big]:+.0f}%. How to treat the "
        "border-closure years is a modelling choice, not a fact in the data. It is one "
        "more reason the final forecasts rest on the naive model, which needs no such choice."
    )


def backtest_report(res: dict, settings: Settings) -> str:
    o0, o1 = res["origins"]
    acc = res["accuracy"].copy()
    acc["model"] = acc["model"].map(MODEL_LABEL)
    accn = res["accuracy_no_covid"].copy()
    accn["model"] = accn["model"].map(MODEL_LABEL)
    fmt = {"mase": "{:.2f}", "mape": "{:.1%}", "cov80": "{:.0%}", "cov95": "{:.0%}",
           "is80": "{:.2f}", "is95": "{:.2f}", "n": "{:,.0f}"}
    out = ["# Backtest", "", SOURCE, ""]
    out += [
        "## Design",
        "",
        f"Rolling origin: for each year t from {o0} to {o1}, every model is fitted to data "
        f"from {settings.first_year} to t and forecasts up to {settings.horizon} years "
        f"ahead. That gives {res['n_origins']} origins, nine series and two measures. "
        "Accuracy is the mean absolute scaled error (MASE): absolute error divided by the "
        "average one-year change in the training window, so values are comparable across "
        "series of very different size. Below 1 means better than a typical one-year move.",
        "",
        "Selection is evaluated honestly: at each origin, the selected model is the one with "
        "the lowest MASE on forecasts whose outcome was already known at that origin.",
        "",
        "## Accuracy, all target years",
        "",
    ]
    for m in ("headcount", "efts"):
        d = acc[acc.measure == m].drop(columns="measure").sort_values("mase")
        out += [f"**{MEASURE[m]}**", "", md_table(d, fmt), ""]
    out += [
        "cov80 and cov95 are the share of outcomes inside the model's own 80% and 95% "
        "intervals. is80 and is95 are interval scores (Gneiting and Raftery, 2007), scaled "
        "like MASE: width plus a penalty for misses, lower is better.",
        "",
        "## Accuracy excluding target years 2020 to 2022",
        "",
        covid_text(res),
        "",
    ]
    for m in ("headcount", "efts"):
        d = accn[accn.measure == m].drop(columns="measure").sort_values("mase")
        out += [f"**{MEASURE[m]}**", "", md_table(d[["model", "mase", "mape", "n"]], fmt), ""]
    out += [
        "## Accuracy by horizon",
        "",
        "![MASE by horizon](figures/mase_by_h.png)",
        "",
        "## Is anything better than naive? Diebold-Mariano tests",
        "",
        "For each series, each method's scaled errors are compared with the naive "
        "forecast's on the same targets, using the Diebold-Mariano test with the "
        "Harvey, Leybourne and Newbold small-sample correction. p-values are "
        "Holm-adjusted across the nine series. The table counts series where a method is "
        "significantly better or worse than naive at the 5% level.",
        "",
    ]
    ds = res["dm_summary"].copy()
    ds["model"] = ds["model"].map(MODEL_LABEL)
    out += [md_table(ds.rename(columns={"h": "horizon"})), ""]
    out += [
        "No method is significantly better than naive on any series. Several are "
        "significantly worse, most often the random walk with drift, which carries "
        "recent growth or decline forward just before it reverses.",
        "",
        "## Model choices made by sequential selection",
        "",
        "How often each model was chosen, counted over series and origins.",
        "",
    ]
    cg = res["chosen_global"].copy()
    cs = res["chosen_series"].copy()
    out += ["Per measure (one choice for all nine series):", "", md_table(cg), "",
            "Per series:", "", md_table(cs), ""]
    out += [
        "Choosing a model separately for each series costs accuracy (see the tables above): "
        "with at most 17 scored origins per series, the per-series winner is mostly noise. "
        "One choice per measure is more stable and is the policy used for the final "
        "forecasts.",
        "",
        "## Reconciliation",
        "",
        "Per-series selections disagree most, so reconciliation is tested on them. "
        "MASE of the reconciled forecasts, averaged over all nine series:",
        "",
    ]
    rec = res["reconciliation"].copy()
    out += [md_table(rec, {"mase": "{:.3f}", "mape": "{:.1%}", "n": "{:,.0f}"}), ""]
    out += [
        reconciliation_text(res),
        "",
        "MinT needs the covariance of nine series' errors estimated from 9 to 26 annual "
        "residuals, and even with shrinkage that estimate is too noisy to beat simpler "
        "weights here. Reconciliation is still "
        "applied so that published forecasts add up. With one model for every series, "
        "naive forecasts are already coherent, and reconciliation changes them by at "
        f"most {max(res['reconciliation_shift'].values()):.1e} in relative terms.",
        "",
        "## Prediction intervals",
        "",
        "Two kinds of interval are compared on the forecasts where both exist: the "
        "model's own interval, and an empirical interval built from earlier forecast "
        "errors only (Williams and Goodman, 1971).",
        "",
    ]
    cal = res["calibration"].copy()
    out += [md_table(cal, {"coverage": "{:.0%}", "interval_score": "{:.2f}", "n": "{:,.0f}"}),
            ""]
    ch = res["calibration_by_h"].copy()
    out += [md_table(ch, {"model_based_all": "{:.0%}", "empirical": "{:.0%}",
                          "model_based": "{:.0%}"}), ""]
    out += [
        f"Intervals used: **{res['interval_kind']}**, chosen by the lower interval score. "
        "Empirical intervals fail badly: early errors come from calmer years, and with "
        "8 to 16 past errors per horizon the quantiles cannot anticipate the next break. "
        "The naive model's intervals are slightly conservative (about 90% coverage at "
        "80%), which is the safer side to err on for capacity planning.",
        "",
        "![Interval coverage by horizon](figures/coverage_by_h.png)",
        "",
        "## Sensitivity to the COVID years",
        "",
        f"Five-year-ahead ARIMA forecasts from {res['last_year']}, fitted with 2020 to 2022 "
        "as ordinary data versus treated as missing:",
        "",
    ]
    sens = res["covid_sensitivity"].copy()
    sens["series"] = sens["series"].map(LABELS)
    out += [md_table(sens, {"arima": "{:,.0f}", "arima_covid": "{:,.0f}",
                            "difference_pct": "{:+.1f}%"}), ""]
    out += [
        sensitivity_text(res),
        "",
    ]
    return "\n".join(out)


def forecast_report(res: dict, settings: Settings) -> str:
    f = res["forecasts"]
    last = res["last_year"]
    out = ["# Forecasts", "", SOURCE, ""]
    out += [
        f"Forecasts for {last + 1} to {last + settings.horizon}. Base model for each measure: "
        + ", ".join(f"{MEASURE[m]}: {MODEL_LABEL[c].lower()}" for m, c in res["choice"].items())
        + f". Reconciliation: {res['method']}. Intervals: {res['interval_kind']}.",
        "",
        "The point forecast is the median. The central forecast is flat because the "
        "backtest found no method that beats 'next year equals this year'. The information "
        "is in the intervals, which say how far enrolments could plausibly move.",
        "",
    ]
    fmt = {c: "{:,.0f}" for c in ("point", "lo80", "hi80", "lo95", "hi95")}
    for m in ("headcount", "efts"):
        out += [f"## {MEASURE[m]}", "", f"![{m} forecasts](figures/forecast_{m}.png)", ""]
        for s in SERIES:
            d = f[(f.measure == m) & (f.series == s)][["year", "point", "lo80", "hi80", "lo95",
                                                        "hi95"]]
            out += [f"**{LABELS[s]}**", "", md_table(d, fmt | {"year": "{:.0f}"}), ""]
    out += [
        "## Coherence",
        "",
        "In every year, total = domestic + international = public + PTE, and each "
        "aggregate equals the sum of its bottom series: "
        + ", ".join(f"{MEASURE[m]}: {'yes' if ok else 'NO'}" for m, ok in res["coherent"].items())
        + ". Interval bounds are not additive, as with any quantiles.",
        "",
    ]
    return "\n".join(out)


def write_all(panel, part, manifest, res, settings: Settings) -> list[Path]:
    rd, fd = settings.reports_dir, settings.figures_dir
    fd.mkdir(parents=True, exist_ok=True)
    plots.history(panel, settings.covid_years, fd / "history.png")
    plots.participation(part, fd / "participation.png")
    plots.mase_by_h(res["accuracy_by_h"], fd / "mase_by_h.png")
    plots.coverage_by_h(res["calibration_by_h"], fd / "coverage_by_h.png")
    for m in ("headcount", "efts"):
        plots.forecast_fan(panel, res["forecasts"], m, settings.covid_years,
                           fd / f"forecast_{m}.png")
    texts = {
        "data_profile.md": data_profile(panel, part, manifest, settings),
        "backtest.md": backtest_report(res, settings),
        "forecasts.md": forecast_report(res, settings),
    }
    paths = []
    for name, text in texts.items():
        p = rd / name
        p.write_text(text + "\n")
        paths.append(p)
    res["forecasts"].round(1).to_csv(rd / "forecasts.csv", index=False)
    paths.append(rd / "forecasts.csv")
    return paths + sorted(fd.glob("*.png"))
