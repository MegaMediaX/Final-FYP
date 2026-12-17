"""Region state machine CLEAR -> WATCH -> FLAGGED with hysteresis (design 7.1). Counters freeze on non-OK frames."""
from __future__ import annotations

import copy

import numpy as np

from .config import Config
from .regions import Region

CLEAR, WATCH, FLAGGED = 0, 1, 2
STATE_NAMES = {CLEAR: "CLEAR", WATCH: "WATCH", FLAGGED: "FLAGGED"}
HOUR = 3600.0


def new_machine() -> dict:
    return {"state": CLEAR, "on": [], "off": 0, "since": None}


def advance(m: dict, on: bool, off: bool, t: float, cfg: Config) -> dict:
    """One OK frame of evidence. `on` and `off` are never both true; neither = hysteresis band (freeze)."""
    m = copy.deepcopy(m)
    span_max, span_min = cfg["region.span_max_h"] * HOUR, cfg["region.span_min_h"] * HOUR - 1e-6
    m["on"] = [x for x in m["on"] if t - x <= span_max]
    if on:
        m["on"].append(t)
        m["off"] = 0
    elif off:
        m["off"] += 1
        if m["state"] != FLAGGED:
            m["on"] = []
    if m["state"] == FLAGGED:
        if m["off"] >= cfg["region.n_off"]:
            return {"state": CLEAR, "on": [], "off": 0, "since": None}
        return m
    if len(m["on"]) >= cfg["region.n_on"] and m["on"][-1] - m["on"][0] >= span_min:
        m["state"], m["since"] = FLAGGED, t
    else:
        m["state"] = WATCH if m["on"] else CLEAR
    return m


def match_and_step(table: dict[int, dict], prev_label: np.ndarray, regions: list[Region],
                   evidence: list[tuple[bool, bool]], t: float, next_id: int, cfg: Config
                   ) -> tuple[dict[int, dict], np.ndarray, int]:
    """Give each region the machine of its largest-overlap predecessor, advance it, build the new label image.
    A predecessor passes its id to its largest successor only; other successors get a copy under a fresh id."""
    new_table: dict[int, dict] = {}
    label = np.zeros(prev_label.shape, np.int32)
    claimed: set[int] = set()
    for reg, (on, off) in sorted(zip(regions, evidence), key=lambda p: -p[0].n_sub):
        counts = np.bincount(prev_label[reg.mask].ravel())
        counts[0] = 0
        pred = int(counts.argmax()) if counts.size and counts.max() > 0 and int(counts.argmax()) in table else 0
        base = table.get(pred) if pred else None
        if pred and pred not in claimed:
            mid = pred
            claimed.add(pred)
        else:
            mid, next_id = next_id, next_id + 1
        m = advance(base if base is not None else new_machine(), on, off, t, cfg)
        new_table[mid] = m
        reg.machine_id, reg.state = mid, m["state"]
        label[reg.mask] = mid
    return new_table, label, next_id
