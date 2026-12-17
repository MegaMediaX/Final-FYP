"""Grid geometry: ROI, sub-cells, cells, static masks (design 1.2)."""
from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np

from .config import Config
from .features import subcell_mask


@dataclass(frozen=True)
class GridSpec:
    roi: tuple[int, int, int, int]
    sub_shape: tuple[int, int]       # (SR, SC), trimmed to whole cells
    cell_shape: tuple[int, int]      # (R, C)
    k: int                           # sub-cells per cell side
    static_valid: np.ndarray         # (SR, SC) False for excluded cells, masks, card patches
    excluded: np.ndarray             # (R, C) True for grid.exclude_cells

    def cell_id(self, r: int, c: int) -> str:
        return f"r{r}c{c}"


def parse_cell_id(text: str) -> tuple[int, int]:
    m = re.fullmatch(r"r(\d+)c(\d+)", text.strip())
    if not m:
        raise ValueError(f"bad cell id: {text!r}")
    return int(m.group(1)), int(m.group(2))


def build_grid(cfg: Config) -> GridSpec:
    sub, k = cfg["grid.subcell_px"], cfg["grid.subcells_per_cell"]
    x0, y0, x1, y1 = cfg["grid.roi"]
    nr, nc = ((y1 - y0) // sub // k), ((x1 - x0) // sub // k)
    roi = (x0, y0, x0 + nc * k * sub, y0 + nr * k * sub)
    shape = (nr * k, nc * k)
    rects = list(cfg["grid.mask_rects"])
    if cfg["reference.mode"] == "card":
        rects += [cfg["reference.white_rect"], cfg["reference.black_rect"]]
    static = ~subcell_mask(shape, roi, rects, sub)
    excluded = np.zeros((nr, nc), bool)
    for text in cfg["grid.exclude_cells"]:
        r, c = parse_cell_id(text)
        if r < nr and c < nc:
            excluded[r, c] = True
    static = static & ~np.kron(excluded, np.ones((k, k), bool))
    return GridSpec(roi, shape, (nr, nc), k, static, excluded)
