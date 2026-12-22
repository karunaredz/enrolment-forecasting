"""Synthetic workbooks laid out like the Education Counts tables, so tests need no download."""

from __future__ import annotations

import numpy as np
import openpyxl
import pandas as pd
import pytest

from enrolfc.config import Settings


def long_sheet(ws, title, years, dom_pub, intl_pub, dom_all, intl_all, group2):
    ws.append([None, title])
    ws.append([None, "Year", "Domestic", "International", "Total", "Domestic", "International",
               "Total"])
    ws.append([None, None, "Public providers", None, None, group2])
    for row in zip(years, dom_pub, intl_pub, dom_all, intl_all, strict=True):
        y, dp, ip, da, ia = row
        ws.append([None, y, dp, ip, dp + ip, da, ia, da + ia])
    ws.append([None, "Notes:"])
    ws.append([1, "Data are rounded to the nearest 5."])


def make_bottom(years, seed=0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n = len(years)
    base = {"domestic_public": 250_000, "domestic_pte": 45_000,
            "international_public": 35_000, "international_pte": 12_000}
    out = {}
    for i, (k, v) in enumerate(base.items()):
        steps = rng.normal(0, 0.03 + 0.02 * i, n).cumsum()
        out[k] = np.round(v * np.exp(steps) / 5) * 5
    return pd.DataFrame(out, index=pd.Index(years, name="year"))


@pytest.fixture
def bottom():
    return make_bottom(np.arange(1999, 2019))


@pytest.fixture
def workbooks(tmp_path, bottom):
    years = list(bottom.index)
    dp = bottom.domestic_public.tolist()
    ip = bottom.international_public.tolist()
    da = (bottom.domestic_public + bottom.domestic_pte).tolist()
    ia = (bottom.international_public + bottom.international_pte).tolist()

    wb = openpyxl.Workbook()
    wb.active.title = "Index"
    long_sheet(wb.create_sheet("ENR.2"), "Students 1965-2018", years, dp, ip, da, ia,
               "Public and private training establishments")
    wb.save(tmp_path / "provider-based-enrolments-2018.xlsx")

    wb = openpyxl.Workbook()
    wb.active.title = "Index"
    long_sheet(wb.create_sheet("EFT.1"), "EFTS 1994-2018", years,
               [x * 0.6 for x in dp], [x * 0.7 for x in ip],
               [x * 0.6 for x in da], [x * 0.7 for x in ia],
               "Public and Private Training Establishments")
    wb.save(tmp_path / "Provider-based-equivalent-full-time-students-2018-v2.xlsx")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Information"
    ws = wb.create_sheet("ppn rate 1")
    ws.append(["Participation rates of domestic students"])
    ws.append([])
    pyears = list(range(2003, 2019))
    ws.append(["Subsector", "Level/type of study", "Ethnic group", "Age group", "Gender"]
              + pyears)
    ages = ["Under 18 years", "18-19 years", "20-24 years", "25-39 years", "40 years & over",
            "Total"]
    for sub in ("Universities", "Tertiary providers only", "Total"):
        for age in ages:
            rate = 0.1 if sub == "Tertiary providers only" else 0.5
            ws.append([sub, "Total of formal qualifications", "Total", age, "Total"]
                      + [rate] * len(pyears))
    wb.save(tmp_path / "Participation-rates-2003-2018.xlsx")
    return tmp_path


@pytest.fixture
def settings(workbooks, tmp_path):
    return Settings(raw_dir=workbooks, processed_dir=tmp_path / "processed",
                    reports_dir=tmp_path / "reports", first_origin=2012, horizon=3)
