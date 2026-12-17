import datetime as dt

import numpy as np

from molddet.cells import CLEAR, FLAGGED, WATCH, Machine, aggregate, combined_labels, new_machine, step
from molddet.config import load_config

CFG = load_config(None)
T0 = dt.datetime(2026, 1, 1)


def test_aggregate_area_and_unknown():
    active = np.zeros((10, 10), bool)
    active[:5, :5][:2, :2] = True          # 4 of 25 in cell (0,0)
    valid = np.ones((10, 10), bool)
    valid[5:, 5:][:4, :] = False           # cell (1,1) mostly invalid
    area, n_valid, known = aggregate(active, valid, 5, 0.6)
    assert np.isclose(area[0, 0], 4 / 25)
    assert not known[1, 1] and np.isnan(area[1, 1])
    assert known[0, 1]


def _run(seq, n_on=4, n_off=6, min_on=2.0, cells=(1, 1)):
    m = new_machine(cells)
    out = []
    for i, (on, off) in enumerate(seq):
        ts = i  # hours
        m = step(m, np.full(cells, on), np.full(cells, off), np.ones(cells, bool), float(ts), n_on, n_off, min_on)
        out.append(int(m.state[0, 0]))
    return out, m


def test_flags_after_n_on_consecutive():
    states, _ = _run([(True, False)] * 5)
    assert states == [WATCH, WATCH, WATCH, FLAGGED, FLAGGED]


def test_watch_resets_without_evidence():
    states, m = _run([(True, False)] * 3 + [(False, False)])
    assert states[-1] == CLEAR and m.k[0, 0] == 0


def test_burst_cannot_satisfy_min_on_hours():
    m = new_machine((1, 1))
    for ts in (0.0, 0.25, 0.5, 0.75):     # four frames within 45 min
        m = step(m, np.ones((1, 1), bool), np.zeros((1, 1), bool), np.ones((1, 1), bool), ts, 4, 6, 2.0)
    assert m.state[0, 0] == WATCH
    m = step(m, np.ones((1, 1), bool), np.zeros((1, 1), bool), np.ones((1, 1), bool), 2.5, 4, 6, 2.0)
    assert m.state[0, 0] == FLAGGED


def test_hysteresis_needs_n_off_and_resets_on_non_off():
    seq = [(True, False)] * 4 + [(False, True)] * 5 + [(False, False)] + [(False, True)] * 5
    states, _ = _run(seq)
    assert states[3] == FLAGGED
    assert states[8] == FLAGGED            # only 5 off frames
    assert states[9] == FLAGGED            # reset
    assert states[-1] == FLAGGED           # 5 again, still not 6
    states2, _ = _run([(True, False)] * 4 + [(False, True)] * 6)
    assert states2[-1] == CLEAR


def test_unknown_cells_frozen():
    m = new_machine((1, 1))
    for ts in range(3):
        m = step(m, np.ones((1, 1), bool), np.zeros((1, 1), bool), np.ones((1, 1), bool), float(ts), 4, 6, 2.0)
    frozen = step(m, np.zeros((1, 1), bool), np.zeros((1, 1), bool), np.zeros((1, 1), bool), 3.0, 4, 6, 2.0)
    assert frozen.state[0, 0] == WATCH and frozen.k[0, 0] == 3


def test_n_on_one_flags_immediately():
    states, _ = _run([(True, False)], n_on=1, min_on=0.0)
    assert states == [FLAGGED]


def test_labels_priority_and_confirmed():
    g = np.array([[FLAGGED, CLEAR, CLEAR, WATCH]])
    w = np.array([[FLAGGED, FLAGGED, WATCH, CLEAR]])
    ever_w = np.array([[True, True, False, False]])
    known = np.array([[True, True, True, False]])
    lab = combined_labels(g, w, ever_w, known, np.zeros((1, 4), int))
    assert lab.tolist() == [["TRICHODERMA_CONFIRMED", "WHITE_ANOMALY", "WATCH", "UNKNOWN"]]
    lab2 = combined_labels(np.array([[FLAGGED]]), np.array([[CLEAR]]), np.array([[False]]),
                           np.array([[True]]), np.array([[0]]))
    assert lab2[0, 0] == "GREEN_MOLD"
    lab3 = combined_labels(np.array([[CLEAR]]), np.array([[CLEAR]]), np.array([[False]]),
                           np.array([[True]]), np.array([[2]]))
    assert lab3[0, 0] == "PROBABLE_MUSHROOM"
