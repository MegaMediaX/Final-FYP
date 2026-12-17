"""Grid, static validity mask and the ground-area map a(s) in mm2 (design 1.1, 1.2)."""
from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np

from .config import Config, ConfigError


@dataclass(frozen=True)
class Geometry:
    roi: tuple[int, int, int, int]
    sub_shape: tuple[int, int]       # (SR, SC)
    cell_shape: tuple[int, int]      # (R, C)
    k: int                           # sub-cells per cell side
    sub: int                         # pixels per sub-cell side
    static_valid: np.ndarray         # (SR, SC) False for excluded cells and masked rectangles
    excluded: np.ndarray             # (R, C)
    area: np.ndarray                 # (SR, SC) mm2 per sub-cell

    def cell_id(self, r: int, c: int) -> str:
        return f"r{r}c{c}"

    @property
    def mm_per_px(self) -> np.ndarray:
        """(SR, SC) side length of one pixel in mm."""
        return np.sqrt(self.area) / self.sub


def parse_cell_id(text: str) -> tuple[int, int]:
    m = re.fullmatch(r"r(\d+)c(\d+)", text.strip())
    if not m:
        raise ConfigError(f"bad cell id: {text!r}")
    return int(m.group(1)), int(m.group(2))


def _mask_rects(shape, roi, rects, sub) -> np.ndarray:
    out = np.zeros(shape, bool)
    x0, y0 = roi[0], roi[1]
    for rx0, ry0, rx1, ry1 in rects:
        c0, c1 = max((rx0 - x0) // sub, 0), min((rx1 - 1 - x0) // sub, shape[1] - 1)
        r0, r1 = max((ry0 - y0) // sub, 0), min((ry1 - 1 - y0) // sub, shape[0] - 1)
        if c0 <= c1 and r0 <= r1:
            out[r0:r1 + 1, c0:c1 + 1] = True
    return out


def build_geometry(cfg: Config) -> Geometry:
    sub, k = cfg["grid.subcell_px"], cfg["grid.subcells_per_cell"]
    x0, y0, x1, y1 = cfg["grid.roi"]
    nr, nc = (y1 - y0) // sub // k, (x1 - x0) // sub // k
    if nr < 1 or nc < 1:
        raise ConfigError("grid.roi is smaller than one cell")
    roi = (x0, y0, x0 + nc * k * sub, y0 + nr * k * sub)
    shape = (nr * k, nc * k)
    rects = list(cfg["grid.mask_rects"])
    for key in ("white_rect", "black_rect", "white2_rect", "black2_rect"):
        if cfg[f"card.{key}"] is not None:
            rects.append(cfg[f"card.{key}"])
    static = ~_mask_rects(shape, roi, rects, sub)
    excluded = np.zeros((nr, nc), bool)
    for text in cfg["grid.exclude_cells"]:
        r, c = parse_cell_id(text)
        if not (r < nr and c < nc):
            raise ConfigError(f"grid.exclude_cells: {text!r} is outside the {nr}x{nc} cell grid")
        excluded[r, c] = True
    static &= ~np.kron(excluded, np.ones((k, k), bool))
    if cfg["geometry.area_map"] is not None:
        area = np.load(cfg["geometry.area_map"]).astype(np.float64)
        if area.shape != shape:
            raise ConfigError(f"geometry.area_map shape {area.shape} != sub-cell grid {shape}")
    else:  # uniform: (bed width / ROI width in px)^2 * sub^2 (design 1.2)
        side = cfg["geometry.bed_width_mm"] / (roi[2] - roi[0]) * sub
        area = np.full(shape, side * side)
    return Geometry(roi, shape, (nr, nc), k, sub, static, excluded, area)


def cell_sum(arr: np.ndarray, k: int) -> np.ndarray:
    """Sum of a (SR, SC) array over each k x k cell."""
    nr, nc = arr.shape[0] // k, arr.shape[1] // k
    return arr[: nr * k, : nc * k].reshape(nr, k, nc, k).sum(axis=(1, 3))
