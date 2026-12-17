import datetime as dt
import json

import numpy as np
import pytest

from molddet.cells import FLAGGED
from molddet.config import load_config
from molddet.detector import process_frame
from molddet.events import apply_event
from molddet.grid import build_grid
from molddet.ingest import Event
from molddet.state import new_state

T0 = dt.datetime(2026, 1, 1, 0, 0)


@pytest.fixture(scope="module")
def cfg(tmp_path_factory):
    p = tmp_path_factory.mktemp("c") / "c.json"
    p.write_text(json.dumps({"input": {"expected_size": [160, 160]}, "grid": {"roi": [0, 0, 160, 160]}}))
    return load_config(p)


def bed(seed, gain=(1.0, 1.0, 1.0)):
    rng = np.random.default_rng(seed)
    base = np.array([120.0, 80.0, 50.0])
    img = base + rng.normal(0, 2.0, (160, 160, 3))
    return np.clip(img * np.array(gain), 1, 240)


def paint(img, rect, colour, alpha=1.0):
    x0, y0, x1, y1 = rect
    out = img.copy()
    out[y0:y1, x0:x1] = (1 - alpha) * out[y0:y1, x0:x1] + alpha * np.array(colour)
    return out


def run(cfg, frames, events=()):
    state = new_state("CAM1", build_grid(cfg))
    results = []
    for i, img in enumerate(frames):
        ts = T0 + dt.timedelta(hours=i)
        for ev in events:
            if ev.timestamp == ts:
                state = apply_event(state, ev, cfg)
        if img is not None:
            img = np.clip(img, 0, 255).astype(np.uint8)
        state, res = process_frame(state, cfg, img, ts, f"f{i}.jpg")
        results.append(res)
    return state, results


def test_baseline_then_ok(cfg):
    _, res = run(cfg, [bed(i) for i in range(10)])
    assert [r.status for r in res[:6]] == ["BASELINE_BUILDING"] * 6
    assert all(r.status == "OK" for r in res[6:])
    assert res[6].system_status == "OK" and res[0].system_status == "BASELINE_BUILDING"


def test_clean_bed_never_flags(cfg):
    _, res = run(cfg, [bed(i) for i in range(40)])
    assert not any(r.state_green.max() == FLAGGED or r.state_white.max() == FLAGGED for r in res)


def test_growing_white_patch_flags_only_its_cell(cfg):
    frames = []
    for i in range(30):
        img = bed(i)
        if i >= 8:
            r = min(4 + 4 * (i - 8), 36)
            img = paint(img, (2, 2, 2 + r, 2 + r), (235, 230, 220), alpha=min(1.0, 0.2 * (i - 7)))
        frames.append(img)
    _, res = run(cfg, frames)
    last = res[-1]
    assert last.state_white[0, 0] == FLAGGED
    assert last.state_white[1, 1] != FLAGGED
    assert last.system_status == "ALARM_WHITE"
    assert last.labels[0, 0] in ("WHITE_ANOMALY", "TRICHODERMA_CONFIRMED")
    rates = [r.cells.rate_w[0, 0] for r in res if r.cells is not None]
    assert np.nanmax(rates) > 0.2


def test_green_patch_flags_green_then_confirmed(cfg):
    frames = []
    for i in range(36):
        img = bed(i)
        if i >= 8:
            img = paint(img, (82, 82, 122, 122), (40, 150, 40), alpha=min(1.0, 0.25 * (i - 7)))
        frames.append(img)
    _, res = run(cfg, frames)
    assert res[-1].state_green[1, 1] == FLAGGED
    assert res[-1].system_status == "ALARM_GREEN"
    assert res[-1].cells.area_g[1, 1] > 0.3


def test_global_gain_changes_are_absorbed(cfg):
    gains = [(1.0, 1.0, 1.0)] * 8 + [(1.3, 1.3, 1.3), (0.8, 0.8, 0.8), (1.05, 1.0, 0.97)] * 4
    frames = [bed(i, g) for i, g in enumerate(gains)]
    _, res = run(cfg, frames)
    assert all(r.status in ("OK", "BASELINE_BUILDING") for r in res)
    assert not any(r.state_white.max() == FLAGGED for r in res)


def test_corrupt_duplicate_dark_statuses(cfg):
    frames = [bed(i) for i in range(8)]
    frames.append(None)
    frames.append(frames[7])                  # duplicate of previous image
    frames.append(np.zeros((160, 160, 3)))   # LEDs off
    frames.append(bed(99))
    _, res = run(cfg, frames)
    assert res[8].status == "REJECT_CORRUPT"
    assert res[9].status == "REJECT_CORRUPT" or res[9].status == "REJECT_DUPLICATE"
    assert res[10].status == "REJECT_DARK"
    assert res[11].status == "OK"


def test_duplicate_detected_when_previous_was_good(cfg):
    frames = [bed(i) for i in range(8)] + [bed(7)]
    _, res = run(cfg, frames)
    assert res[8].status == "REJECT_DUPLICATE"


def test_tint_rejected(cfg):
    frames = [bed(i) for i in range(8)] + [bed(8, (0.7, 1.9, 0.7))]
    _, res = run(cfg, frames)
    assert res[8].status == "REJECT_TINT"


def test_rejected_frames_freeze_counters(cfg):
    frames = []
    for i in range(20):
        img = bed(i)
        if i >= 8:
            img = paint(img, (2, 2, 40, 40), (235, 230, 220), alpha=min(1.0, 0.3 * (i - 7)))
        frames.append(img)
    frames.insert(14, np.zeros((160, 160, 3)))
    _, with_dark = run(cfg, frames)
    assert with_dark[14].status == "REJECT_DARK"
    assert with_dark[14].state_white[0, 0] == with_dark[13].state_white[0, 0]
    assert with_dark[14].cells is None


def test_watering_event_suppresses(cfg):
    ev = (Event(T0 + dt.timedelta(hours=10), "CAM1", "watering", ""),)
    frames = [bed(i) for i in range(14)]
    _, res = run(cfg, frames, ev)
    assert [r.status for r in res[10:13]] == ["SUPPRESSED_WATERING"] * 3
    assert res[13].status == "OK"


def test_casing_event_resets_baseline_and_sets_day_count(cfg):
    ev = (Event(T0 + dt.timedelta(hours=12), "CAM1", "casing", ""),)
    _, res = run(cfg, [bed(i) for i in range(24)], ev)
    assert res[11].status == "OK" and res[11].days_since_casing is None
    assert res[12].status == "BASELINE_BUILDING"
    assert res[23].days_since_casing == pytest.approx(11 / 24)


def test_uncorrelated_bed_change_is_global_event(cfg):
    rng = np.random.default_rng(5)
    frames = [bed(i) for i in range(10)]
    noisy = bed(10)
    noisy = noisy * np.exp(np.kron(rng.normal(0, 0.5, (10, 10, 1)), np.ones((16, 16, 3))))
    frames.append(noisy)
    _, res = run(cfg, frames)
    assert res[10].status == "GLOBAL_EVENT"


def test_alarm_latches_until_ack(cfg):
    frames = []
    for i in range(36):
        img = bed(i)
        if 8 <= i < 24:
            img = paint(img, (82, 82, 122, 122), (40, 150, 40), alpha=min(1.0, 0.25 * (i - 7)))
        frames.append(img)
    _, res = run(cfg, frames)
    assert res[-1].state_green[1, 1] != FLAGGED       # patch removed, flag cleared
    assert res[-1].system_status == "ALARM_GREEN"     # still latched
    ack = (Event(T0 + dt.timedelta(hours=35), "CAM1", "ack", ""),)
    _, res2 = run(cfg, frames, ack)
    assert res2[-1].system_status == "OK"
