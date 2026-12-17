import numpy as np
import pytest

from molddet.metrics import (confusion, delay_hours, event_delays, false_alarm_transitions,
                             onset_frames, percentile, prf)


def _truth():
    t = np.zeros((10, 1, 2), bool)
    t[4:, 0, 0] = True          # cell (0,0) positive from frame 4
    return t


def test_onset_frames():
    on = onset_frames(_truth())
    assert on[0, 0] == 4 and on[0, 1] == -1


def test_confusion_with_grace_and_ok_mask():
    truth = _truth()
    pred = np.zeros_like(truth)
    pred[7:, 0, 0] = True       # flagged from frame 7 (3 frames late)
    pred[2, 0, 1] = True        # a false alarm
    ok = np.ones(10, bool)
    strict = confusion(pred, truth, ok, 0)
    assert (strict["tp"], strict["fp"], strict["fn"]) == (3, 1, 3)
    graced = confusion(pred, truth, ok, 4)
    assert (graced["tp"], graced["fp"], graced["fn"]) == (3, 1, 0)
    ok2 = ok.copy()
    ok2[2] = False
    assert confusion(pred, truth, ok2, 0)["fp"] == 0


def test_prf():
    p, r, f = prf(3, 1, 1)
    assert p == pytest.approx(0.75) and r == pytest.approx(0.75) and f == pytest.approx(0.75)
    assert prf(0, 0, 0) == (None, None, None)


def test_delay_hours_and_missed():
    truth = _truth()
    pred = np.zeros_like(truth)
    pred[7:, 0, 0] = True
    d = delay_hours(pred, onset_frames(truth), np.arange(10) * 1.0)
    assert d == [3.0]
    assert delay_hours(np.zeros_like(truth), onset_frames(truth), np.arange(10) * 1.0) == [None]


def test_false_alarm_transitions_only_clean_cells():
    pred = np.zeros((10, 1, 2), bool)
    pred[2:4, 0, 1] = True
    pred[6:8, 0, 1] = True
    pred[5:, 0, 0] = True
    never_mold = np.array([[False, True]])
    ok = np.ones(10, bool)
    assert false_alarm_transitions(pred, never_mold, ok) == 2


def test_event_delays():
    pred = np.zeros((10, 1, 2), bool)
    pred[6:, 0, 0] = True
    present = np.zeros((10, 1, 2), bool)
    present[3:, 0, 0] = True
    out = event_delays(pred, present, start_frame=3, times_h=np.arange(10) * 1.0)
    assert out == 3.0
    assert event_delays(np.zeros_like(pred), present, 3, np.arange(10) * 1.0) is None


def test_percentile_handles_none():
    assert percentile([1.0, 2.0, 3.0, None], 50) == 2.0
    assert percentile([None], 50) is None
