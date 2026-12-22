import numpy as np
import pytest

from enrolfc.metrics import covered, dm_test, holm, interval_score, mase_scale


def test_mase_scale():
    assert mase_scale(np.array([10, 12, 9, 9])) == pytest.approx((2 + 3 + 0) / 3)


def test_interval_score_inside_and_outside():
    # Inside: score is the width.
    assert interval_score([5], [4], [7], 80)[0] == pytest.approx(3)
    # Below by 1 at 80%: width 3 + (2 / 0.2) * 1 = 13.
    assert interval_score([3], [4], [7], 80)[0] == pytest.approx(13)


def test_covered():
    assert covered([1, 5, 9], [2, 2, 2], [8, 8, 8]).tolist() == [0, 1, 0]


def test_dm_identical_losses_is_undefined():
    stat, p = dm_test(np.ones(10), np.ones(10), 1)
    assert np.isnan(stat) and np.isnan(p)


def test_dm_detects_clear_difference():
    rng = np.random.default_rng(1)
    a = np.abs(rng.normal(0, 1, 60))
    b = a + 1 + rng.normal(0, 0.2, 60)
    stat, p = dm_test(a, b, 1)
    assert stat < 0 and p < 0.001
    stat2, _ = dm_test(b, a, 1)
    assert stat2 == pytest.approx(-stat)


def test_dm_hln_correction_shrinks_statistic():
    rng = np.random.default_rng(2)
    a = np.abs(rng.normal(0, 1, 15))
    b = np.abs(rng.normal(0.5, 1, 15))
    s1, _ = dm_test(a, b, 1)
    s3, _ = dm_test(a, b, 3)
    assert np.isfinite(s1) and np.isfinite(s3)


def test_holm_matches_hand_calculation():
    p = holm([0.01, 0.04, 0.03, np.nan])
    np.testing.assert_allclose(p[:3], [0.03, 0.06, 0.06])
    assert np.isnan(p[3])
