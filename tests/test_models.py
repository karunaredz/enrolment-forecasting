import numpy as np
import pytest

from enrolfc.models import arima, drift, fit_all, naive

YEARS = np.arange(2000, 2020)


def series(growth=0.02, noise=0.02, seed=0):
    rng = np.random.default_rng(seed)
    return 100_000 * np.exp(growth * np.arange(len(YEARS)) + rng.normal(0, noise, len(YEARS)))


def test_naive_repeats_last_value():
    y = series()
    f = naive(y, 4)
    np.testing.assert_allclose(f.point, y[-1])
    assert np.all(np.diff(f.upper[80] - f.lower[80]) > 0)  # widens with horizon


def test_drift_recovers_exact_growth():
    y = 1000 * np.exp(0.05 * np.arange(15))
    f = drift(y, 3)
    np.testing.assert_allclose(f.point, 1000 * np.exp(0.05 * np.arange(15, 18)), rtol=1e-10)


@pytest.mark.parametrize("name", ["naive", "drift", "ets", "arima", "arima_covid", "combo"])
def test_every_model_is_well_formed(name):
    fits = fit_all(series(), YEARS, 5, (2016, 2017))
    f = fits[name]
    assert f.point.shape == (5,)
    assert np.all(f.point > 0)
    for lv in (80, 95):
        assert np.all(f.lower[lv] <= f.point + 1e-6)
        assert np.all(f.upper[lv] >= f.point - 1e-6)
    assert np.all(f.upper[95] - f.lower[95] >= f.upper[80] - f.lower[80] - 1e-6)
    assert f.resid.shape == (len(YEARS),)


def test_arima_skips_masked_years():
    y = series(noise=0.005)
    shocked = y.copy()
    shocked[-4:-2] *= 0.5  # two collapsed years, then recovery
    masked = arima(shocked, 3, YEARS, (2016, 2017))
    plain = arima(shocked, 3)
    assert np.isnan(masked.resid[-4:-2]).all()
    assert abs(np.log(masked.point[0] / y[-1])) < abs(np.log(plain.point[0] / y[-1])) + 0.05


def test_covid_model_equals_arima_without_covid_years():
    fits = fit_all(series(), YEARS, 3, (2030,))
    np.testing.assert_allclose(fits["arima_covid"].point, fits["arima"].point)
