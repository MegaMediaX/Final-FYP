import numpy as np

from molddet.scoring import (green_score, log_ratio, texture_change, theil_sen,
                             white_excess, white_score)


def test_log_ratio_zero_when_equal_and_gain_additive():
    m = np.full((2, 2, 3), 0.3)
    assert np.allclose(log_ratio(m, m, 0.01), 0)
    L = log_ratio(m * np.array([2.0, 1.0, 0.5]), m, 0.0)
    np.testing.assert_allclose(L[0, 0], np.log([2, 1, 0.5]))


def test_green_score_design_examples():
    peat = np.array([0.25, 0.18, 0.12])
    green = np.array([0.10, 0.18, 0.08])
    white = np.array([0.60, 0.60, 0.55])
    gs = lambda a, b: green_score(log_ratio(b[None, None], a[None, None], 0.01))[0, 0]
    assert abs(gs(peat, green) - 0.41) < 0.1
    assert gs(peat, white) < 0           # whitening never triggers green


def test_white_score_is_min_channel():
    L = np.array([[[0.5, 0.2, 0.9]]])
    assert white_score(L)[0, 0] == 0.2


def test_white_excess_removes_bed_median():
    ws = np.array([[0.1, 0.1], [0.1, 0.6]])
    valid = np.ones((2, 2), bool)
    e = white_excess(ws, valid)
    assert np.isclose(e[1, 1], 0.5) and np.isclose(e[0, 0], 0.0)


def test_white_excess_nan_for_invalid():
    ws = np.ones((2, 2))
    valid = np.array([[True, True], [True, False]])
    assert np.isnan(white_excess(ws, valid)[1, 1])


def test_theil_sen_exact_line():
    t = np.arange(8) / 24.0
    y = 2.0 + 3.0 * t
    assert np.isclose(theil_sen(t, y, 5, 0.1), 3.0)


def test_theil_sen_robust_to_outliers():
    t = np.arange(12) / 24.0
    y = 1.0 * t
    y[3] = 50
    y[9] = -40
    assert abs(theil_sen(t, y, 5, 0.1) - 1.0) < 0.3


def test_theil_sen_vectorised_and_nan_rules():
    t = np.arange(10) / 24.0
    Y = np.stack([t * 2, t * -1, np.full(10, np.nan)], axis=1)
    out = theil_sen(t, Y, 5, 0.1)
    assert np.allclose(out[:2], [2, -1]) and np.isnan(out[2])


def test_theil_sen_insufficient_points_or_span():
    t = np.arange(4) / 24.0
    assert np.isnan(theil_sen(t, t, 5, 0.0))
    t2 = np.arange(6) / 240.0
    assert np.isnan(theil_sen(t2, t2, 5, 0.25))


def test_texture_change_log():
    assert np.isclose(texture_change(np.array([0.2]), np.array([0.1]), 0.0)[0], np.log(2))
