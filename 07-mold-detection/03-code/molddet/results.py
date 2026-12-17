"""Per-frame result records handed to the output writers and to evaluation."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

import numpy as np

from .cells import FLAGGED
from .system import AlarmState


@dataclass(frozen=True)
class CellOutput:
    """Arrays shaped (R, C) unless noted; one row per cell in cells.csv."""
    n_valid: np.ndarray
    mean: np.ndarray        # (R, C, 3) median m_c
    L: np.ndarray           # (R, C, 3) median log ratio
    gs_max: np.ndarray
    e_max: np.ndarray
    area_g: np.ndarray
    area_w: np.ndarray
    rate_g: np.ndarray
    rate_w: np.ndarray
    n_mushroom: np.ndarray
    state_g: np.ndarray
    state_w: np.ndarray
    count_on_w: np.ndarray
    count_off_w: np.ndarray
    count_on_g: np.ndarray
    count_off_g: np.ndarray
    known: np.ndarray


@dataclass(frozen=True)
class FrameResult:
    camera: str
    timestamp: dt.datetime
    file: str
    status: str
    system_status: str
    message: str
    days_since_casing: float | None
    gains: np.ndarray | None
    tint: float | None
    veil: float | None
    texture_shift: float | None
    bed_white_shift: float | None
    valid_subcells: int
    global_jump_frac: float | None
    n_green_active: int
    n_white_active: int
    n_mushroom: int
    state_green: np.ndarray
    state_white: np.ndarray
    labels: np.ndarray
    alarm: AlarmState
    cells: CellOutput | None

    @property
    def flag_green(self) -> np.ndarray:
        return self.state_green == FLAGGED

    @property
    def flag_white(self) -> np.ndarray:
        return self.state_white == FLAGGED

    @property
    def flagged(self) -> np.ndarray:
        return self.flag_green | self.flag_white
