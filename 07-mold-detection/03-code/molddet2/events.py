"""Apply farmer events (start, casing, rebaseline, watering, harvest, pinning, ack) to a camera state."""
from __future__ import annotations

import numpy as np

from .config import Config
from .geometry import Geometry
from .ingest import Event
from .refstore import bed_median, short_reference
from .state import AlarmState, CamState, reset_cycle, wipe_white


def apply_event(state: CamState, ev: Event, geo: Geometry, cfg: Config) -> CamState:
    if ev.kind == "casing":
        s = reset_cycle(state, geo).but(casing_t=ev.t, pinning_t=None, ref_t0=ev.t, ref_delay_h=cfg["references.casing_delay_h"],
                                        alarm=AlarmState(), ack_pending=False)
        return s
    if ev.kind in ("start", "rebaseline"):
        s = reset_cycle(state, geo).but(ref_t0=ev.t, ref_delay_h=cfg["references.start_delay_h"])
        return s.but(alarm=AlarmState(), ack_pending=False) if ev.kind == "rebaseline" else s.but(alarm=state.alarm)
    if ev.kind == "watering":
        short = short_reference(state.ring, ev.t, cfg)
        if short is not None:
            pre = bed_median(short, np.isfinite(short).all(axis=-1)).tolist()
        else:       # no short reference (e.g. right after fog): the last OK frame's bed median (review C2)
            pre = state.ring.bm[-1].astype(float).tolist() if len(state.ring) else None
        return state.but(wet_start=ev.t, wet_pre=pre, wet_dark=False, wet_n=0)
    if ev.kind == "ack":
        return state.but(ack_pending=True)
    if ev.kind == "pinning":
        return state.but(pinning_t=ev.t if state.pinning_t is None else state.pinning_t)
    if ev.kind == "harvest":   # the next flush starts clean (design 5.4 item 5)
        s = wipe_white(state, geo)
        return s.but(pinning_t=ev.t if s.pinning_t is None else s.pinning_t)
    return state


def apply_due_events(state: CamState, events: tuple[Event, ...], cursor: int, t: float, geo: Geometry,
                     cfg: Config) -> tuple[CamState, int]:
    """Apply, in order, every not-yet-applied event for this camera with time <= t."""
    while cursor < len(events) and events[cursor].t <= t:
        if events[cursor].camera in (state.camera, "ALL"):
            state = apply_event(state, events[cursor], geo, cfg)
        cursor += 1
    return state, cursor
