import numpy as np
import pandas as pd
import pytest

from enrolfc import backtest, forecast, intervals
from enrolfc.hierarchy import SERIES

MODELS = ("naive", "drift", "ets", "arima", "arima_covid", "combo")


def test_backtest_has_no_look_ahead(bottom, settings):
    bt = backtest.run({"headcount": bottom}, settings, models=("naive", "drift"), n_jobs=1)
    fc = bt["forecasts"]
    assert (fc.year > fc.origin).all()
    assert (fc.year <= bottom.index.max()).all()
    # Training residuals never go past the origin.
    r = bt["resid"]
    assert (r.year <= r.origin).all()
    # Final forecasts start the year after the data ends.
    assert bt["final"].year.min() == bottom.index.max() + 1


def test_naive_forecast_matches_last_value(bottom, settings):
    bt = backtest.run({"headcount": bottom}, settings, models=("naive",), n_jobs=1)
    fc = bt["forecasts"]
    row = fc[(fc.series == "domestic_public") & (fc.origin == 2014) & (fc.h == 2)].iloc[0]
    assert row.point == pytest.approx(bottom.loc[2014, "domestic_public"])
    assert row.actual == bottom.loc[2016, "domestic_public"]


def test_sequential_selection_uses_only_known_outcomes():
    # Model "b" is far better on targets after 2015; selection at 2013 must not know it.
    rows = []
    for origin in range(2010, 2018):
        for h in (1, 2):
            year = origin + h
            for model, err in (("a", 1.0), ("b", 5.0 if year <= 2015 else 0.1)):
                rows.append({"measure": "m", "series": "s", "model": model, "origin": origin,
                             "h": h, "year": year, "ase": err, "point": 1.0})
    sel = backtest.sequential_selection(pd.DataFrame(rows), "series")
    at = sel.drop_duplicates("origin").set_index("origin")["chosen"]
    assert at[2013] == "a"
    assert at[2017] == "a"  # by 2017, b's later wins have not yet outweighed its early losses


def test_sequential_intervals_ignore_future_errors():
    rows = []
    for origin in range(2000, 2020):
        rows.append({"measure": "m", "series": "s", "h": 1, "origin": origin, "year": origin + 1,
                     "log_error": 0.01 if origin < 2012 else 5.0})
    seq = intervals.sequential(pd.DataFrame(rows), (80,), 8)
    early = seq[seq.origin == 2010].iloc[0]
    assert early["hi80"] < 1.02  # the huge later errors were not used
    assert np.isnan(seq[seq.origin == 2005].iloc[0]["lo80"])  # too few errors yet


def test_full_pipeline_is_coherent(bottom, settings):
    bt = backtest.run({"headcount": bottom, "efts": bottom * 0.65}, settings, models=MODELS,
                      n_jobs=1)
    res = forecast.build(bt, settings)
    assert all(res["coherent"].values())
    f = res["forecasts"]
    assert set(f.series) == set(SERIES)
    assert (f.lo80 <= f.point + 1e-6).all() and (f.hi80 >= f.point - 1e-6).all()
    assert (f.lo95 <= f.lo80 + 1e-6).all() and (f.hi95 >= f.hi80 - 1e-6).all()
    assert res["interval_kind"] in ("model-based", "empirical")
