import numpy as np

from molddet.config import load_config
from molddet.subcells import (effective_e_on, mushroom_mask, stage_factor, update_green,
                              update_white)

CFG = load_config(None)


def _a(v):
    return np.array([[v]], float)


def test_green_hysteresis():
    valid = np.ones((1, 1), bool)
    ok = np.ones((1, 1), bool)
    on = update_green(np.zeros((1, 1), bool), _a(0.21), ok, valid, CFG)
    assert on[0, 0]
    still = update_green(on, _a(0.15), ok, valid, CFG)       # between off (0.12) and on (0.20)
    assert still[0, 0]
    off = update_green(still, _a(0.10), ok, valid, CFG)
    assert not off[0, 0]
    not_on = update_green(np.zeros((1, 1), bool), _a(0.15), ok, valid, CFG)
    assert not not_on[0, 0]


def test_green_requires_valid_and_abs_check():
    prev = np.zeros((1, 1), bool)
    assert not update_green(prev, _a(0.5), np.zeros((1, 1), bool), np.ones((1, 1), bool), CFG)[0, 0]
    assert not update_green(prev, _a(0.5), np.ones((1, 1), bool), np.zeros((1, 1), bool), CFG)[0, 0]


def test_white_needs_excess_and_rate_to_switch_on():
    prev = np.zeros((1, 1), bool)
    ok = np.ones((1, 1), bool)
    e_eff = _a(0.25)
    assert update_white(prev, _a(0.3), _a(0.5), e_eff, ok, ok, CFG)[0, 0]
    assert not update_white(prev, _a(0.3), _a(0.05), e_eff, ok, ok, CFG)[0, 0]   # too slow
    assert not update_white(prev, _a(0.3), _a(np.nan), e_eff, ok, ok, CFG)[0, 0]  # rate undefined
    assert not update_white(prev, _a(0.2), _a(0.5), e_eff, ok, ok, CFG)[0, 0]    # excess too small


def test_white_stays_on_without_rate():
    prev = np.ones((1, 1), bool)
    ok = np.ones((1, 1), bool)
    assert update_white(prev, _a(0.20), _a(0.0), _a(0.25), ok, ok, CFG)[0, 0]
    assert not update_white(prev, _a(0.10), _a(0.0), _a(0.25), ok, ok, CFG)[0, 0]


def test_effective_threshold_noise_and_stage():
    noise = np.array([[0.01, 0.2]])
    e = effective_e_on(noise, 1.5, CFG)
    np.testing.assert_allclose(e, [[0.375, 0.8]])


def test_stage_factor():
    assert stage_factor(None, CFG) == 1.0
    assert stage_factor(3.0, CFG) == 1.5
    assert stage_factor(7.0, CFG) == 1.0


def test_mushroom_small_textured_blob_only_after_pinning_day():
    white = np.zeros((10, 10), bool)
    white[2:4, 2:4] = True
    dT = np.where(white, 0.5, 0.0)
    assert mushroom_mask(white, dT, 8.0, CFG)[2:4, 2:4].all()
    assert not mushroom_mask(white, dT, 3.0, CFG).any()
    assert not mushroom_mask(white, dT, None, CFG).any()
    assert not mushroom_mask(white, np.zeros((10, 10)), 8.0, CFG).any()  # no texture rise


def test_mushroom_large_blob_is_not_mushroom():
    white = np.zeros((10, 10), bool)
    white[1:7, 1:7] = True  # 36 sub-cells
    dT = np.where(white, 0.9, 0.0)
    assert not mushroom_mask(white, dT, 9.0, CFG).any()
