"""Descriptive facts about the series, used in the data profile."""

from __future__ import annotations

import pandas as pd

from .hierarchy import aggregate

PROFILE_YEARS = (1999, 2005, 2010, 2015, 2019, 2022, 2025)


def levels_table(panel: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for measure, bottom in panel.items():
        full = aggregate(bottom)
        for y in PROFILE_YEARS:
            if y not in full.index:
                continue
            r = full.loc[y]
            rows.append(
                {
                    "measure": measure,
                    "year": y,
                    "total": r.total,
                    "domestic": r.domestic,
                    "international": r.international,
                    "international_share": r.international / r.total,
                    "pte_share": r.pte / r.total,
                }
            )
    return pd.DataFrame(rows)


def intensity(panel: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """EFTS per enrolled student: average study load, by residency."""
    hc = aggregate(panel["headcount"])
    ef = aggregate(panel["efts"])
    out = pd.DataFrame(
        {
            "domestic": ef.domestic / hc.domestic,
            "international": ef.international / hc.international,
            "total": ef.total / hc.total,
        }
    )
    return out.loc[[y for y in PROFILE_YEARS if y in out.index]].reset_index()


def key_facts(panel: dict[str, pd.DataFrame]) -> dict:
    facts = {}
    for measure, bottom in panel.items():
        full = aggregate(bottom)
        dom = full.domestic
        intl = full.international
        facts[measure] = {
            "domestic_peak_year": int(dom.idxmax()),
            "domestic_peak": float(dom.max()),
            "domestic_last": float(dom.iloc[-1]),
            "domestic_change_from_peak": float(dom.iloc[-1] / dom.max() - 1),
            "intl_2019": float(intl.loc[2019]),
            "intl_trough_year": int(intl.loc[2019:].idxmin()),
            "intl_trough": float(intl.loc[2019:].min()),
            "intl_last": float(intl.iloc[-1]),
            "intl_recovery": float(intl.iloc[-1] / intl.loc[2019]),
            "last_year": int(full.index.max()),
        }
    return facts


def participation_table(part: pd.DataFrame, years=(2003, 2010, 2019, 2025)) -> pd.DataFrame:
    p = part.pivot(index="age_group", columns="year", values="rate")
    order = ["Under 18 years", "18-19 years", "20-24 years", "25-39 years", "40 years & over"]
    order += ["Total"]
    p = p.loc[order, [y for y in years if y in p.columns]]
    first, last = p.columns[1], p.columns[-1]
    p[f"change {first}-{last} (pp)"] = 100 * (p[last] - p[first])
    p[f"relative change {first}-{last}"] = p[last] / p[first] - 1
    return p.reset_index()
