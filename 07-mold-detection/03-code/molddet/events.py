"""Apply farmer/controller events (casing, rebaseline, watering, ack) to a camera state."""
from __future__ import annotations

import datetime as dt
from dataclasses import replace

import numpy as np

from .cells import new_machine
from .config import Config
from .ingest import Event
from .state import CameraState
from .system import AlarmState


def _reset_baseline(state: CameraState, kind: str, ts: dt.datetime) -> CameraState:
    """New baseline: clear sub-cell/cell states, rate windows and the alarm latch (design 1.5)."""
    z = np.zeros(state.grid.sub_shape, bool)
    return replace(state, baseline=None, samples=(), trigger=kind, trigger_ts=ts,
                   prev_L=None, history=(), green=z, white=z.copy(), mushroom=z.copy(),
                   m_green=new_machine(state.grid.cell_shape), m_white=new_machine(state.grid.cell_shape),
                   white_ever=np.zeros(state.grid.cell_shape, bool), consec_global=0,
                   alarm=AlarmState() if kind != "start" else state.alarm, message="")


def apply_event(state: CameraState, ev: Event, cfg: Config) -> CameraState:
    if ev.kind in ("start", "rebaseline"):
        return _reset_baseline(state, ev.kind, ev.timestamp)
    if ev.kind == "casing":
        return replace(_reset_baseline(state, "casing", ev.timestamp), casing_ts=ev.timestamp)
    if ev.kind == "watering":
        until = ev.timestamp + dt.timedelta(hours=cfg["watering.suppress_hours"])
        return replace(state, suppress_until=until)
    if ev.kind == "ack":
        return replace(state, ack_pending=True)
    return state  # harvest: logged only


def apply_due_events(state: CameraState, events: tuple[Event, ...], cursor: int, ts: dt.datetime,
                     cfg: Config) -> tuple[CameraState, int]:
    """Apply, in order, every not-yet-applied event for this camera with time <= ts."""
    while cursor < len(events) and events[cursor].timestamp <= ts:
        ev = events[cursor]
        if ev.camera in (state.camera, "ALL"):
            state = apply_event(state, ev, cfg)
        cursor += 1
    return state, cursor
