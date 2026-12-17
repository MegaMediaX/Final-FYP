"""Per-frame result records handed to the output writers and to evaluation."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .regions import Region
from .state import AlarmState

FLAG_LABELS = ("GREEN_MOLD", "GREEN_AFTER_WHITE", "WHITE_ANOMALY")


@dataclass(frozen=True)
class CellOutput:
    """Arrays shaped (R, C) unless noted; one cell-log row per cell."""
    n_valid: np.ndarray
    mean: np.ndarray        # (R, C, 3) median card-unit colour over valid sub-cells
    area_w: np.ndarray      # mm2 of white region area falling inside the cell
    area_g: np.ndarray
    rate_w: np.ndarray      # mm2/day, region 24 h slope shared by area
    rate_g: np.ndarray
    labels: np.ndarray      # (R, C) str


@dataclass(frozen=True)
class FrameResult:
    camera: str
    t: float
    file: str
    status: str
    system_status: str
    message: str
    action: str
    card_status: str = "NONE"
    stage: str = "unknown"
    days_since_casing: float | None = None
    white: np.ndarray | None = None
    black: np.ndarray | None = None
    veil: float | None = None
    reference_age_h: float | None = None
    reanchored: bool = False
    ok_share_24h: float | None = None
    valid_subcells: int = 0
    n_green_active: int = 0
    n_white_active: int = 0
    regions: tuple[Region, ...] = ()
    cells: CellOutput | None = None
    alarm: AlarmState = field(default_factory=AlarmState)
    cell_shape: tuple[int, int] = (0, 0)
    degraded: bool = False          # a DEGRADED reason is active (also while an alarm is shown as system_status)

    def _cells_with(self, labels: tuple[str, ...]) -> np.ndarray:
        if self.cells is None:
            return np.zeros(self.cell_shape, bool)
        return np.isin(self.cells.labels, labels)

    @property
    def flag_green(self) -> np.ndarray:
        return self._cells_with(("GREEN_MOLD", "GREEN_AFTER_WHITE"))

    @property
    def flag_white(self) -> np.ndarray:
        return self._cells_with(("WHITE_ANOMALY",))

    @property
    def flagged(self) -> np.ndarray:
        return self.flag_green | self.flag_white

    @property
    def flagged_regions(self) -> tuple[Region, ...]:
        return tuple(r for r in self.regions if r.label in FLAG_LABELS)
