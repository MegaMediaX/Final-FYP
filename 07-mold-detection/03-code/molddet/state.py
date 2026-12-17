"""Immutable per-camera detector state."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

import numpy as np

from .baseline import Baseline, Sample
from .cells import Machine, new_machine
from .grid import GridSpec
from .system import AlarmState


@dataclass(frozen=True)
class HistPoint:
    t: float                 # days
    e: np.ndarray            # (SR, SC) white excess, NaN where invalid
    area_w: np.ndarray       # (R, C)
    area_g: np.ndarray       # (R, C)


@dataclass(frozen=True)
class CameraState:
    camera: str
    grid: GridSpec
    baseline: Baseline | None = None
    samples: tuple[Sample, ...] = ()
    trigger: str | None = None
    trigger_ts: dt.datetime | None = None
    casing_ts: dt.datetime | None = None
    suppress_until: dt.datetime | None = None
    ack_pending: bool = False
    prev_mu: np.ndarray | None = None
    prev_L: np.ndarray | None = None
    history: tuple[HistPoint, ...] = ()
    green: np.ndarray = field(default=None)
    white: np.ndarray = field(default=None)
    mushroom: np.ndarray = field(default=None)
    m_green: Machine = field(default=None)
    m_white: Machine = field(default=None)
    white_ever: np.ndarray = field(default=None)
    consec_global: int = 0
    alarm: AlarmState = AlarmState()
    last_ok: dt.datetime | None = None
    last_ts: dt.datetime | None = None
    recent: tuple[tuple[dt.datetime, str], ...] = ()
    message: str = ""


def new_state(camera: str, grid: GridSpec) -> CameraState:
    z = np.zeros(grid.sub_shape, bool)
    return CameraState(camera=camera, grid=grid, green=z, white=z.copy(), mushroom=z.copy(),
                       m_green=new_machine(grid.cell_shape), m_white=new_machine(grid.cell_shape),
                       white_ever=np.zeros(grid.cell_shape, bool))
