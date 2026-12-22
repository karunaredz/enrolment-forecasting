import numpy as np
import pytest

from enrolfc.hierarchy import SERIES, aggregate, summing_matrix
from enrolfc.reconcile import METHODS, is_coherent, reconcile, shrink_covariance


def test_summing_matrix_shape_and_rows():
    s = summing_matrix()
    assert s.shape == (9, 4)
    assert s[0].tolist() == [1, 1, 1, 1]
    assert s[SERIES.index("public")].tolist() == [1, 0, 1, 0]


def test_aggregate_is_coherent(bottom):
    full = aggregate(bottom)
    assert is_coherent(full.to_numpy().T)
    assert np.allclose(full.domestic + full.international, full.public + full.pte)


@pytest.mark.parametrize("method", METHODS)
def test_reconciled_forecasts_add_up(method):
    rng = np.random.default_rng(0)
    base = rng.uniform(1_000, 50_000, size=(9, 5))
    resid = rng.normal(0, 100, size=(20, 9))
    rec = reconcile(base, method, resid)
    assert rec.shape == base.shape
    assert is_coherent(rec)


@pytest.mark.parametrize("method", METHODS)
def test_coherent_input_is_unchanged(method):
    rng = np.random.default_rng(1)
    bottom = rng.uniform(1_000, 50_000, size=(4, 3))
    coherent = summing_matrix() @ bottom
    resid = rng.normal(0, 100, size=(15, 9))
    np.testing.assert_allclose(reconcile(coherent, method, resid), coherent, rtol=1e-9)


def test_bottom_up_keeps_bottom_series():
    rng = np.random.default_rng(2)
    base = rng.uniform(1_000, 50_000, size=(9, 2))
    rec = reconcile(base, "bottom_up")
    np.testing.assert_allclose(rec[-4:], base[-4:])


def test_shrinkage_is_valid():
    rng = np.random.default_rng(3)
    e = rng.normal(size=(10, 9))  # fewer rows than a stable covariance needs
    w, lam = shrink_covariance(e)
    assert 0 <= lam <= 1
    assert np.all(np.linalg.eigvalsh(w) > 0)


def test_mint_needs_residuals():
    with pytest.raises(ValueError, match="residuals"):
        reconcile(np.ones((9, 1)), "mint")
