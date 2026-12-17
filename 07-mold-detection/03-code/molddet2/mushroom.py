"""Cap-like components inside a white region: compact and sharp-rimmed (design 5.4). Heuristic, unproven on real images."""
from __future__ import annotations

import math

import cv2
import numpy as np

from .config import Config


def _bilinear(img: np.ndarray, ys: np.ndarray, xs: np.ndarray) -> np.ndarray:
    h, w = img.shape
    y0 = np.clip(np.floor(ys).astype(int), 0, h - 2)
    x0 = np.clip(np.floor(xs).astype(int), 0, w - 2)
    fy, fx = np.clip(ys - y0, 0, 1), np.clip(xs - x0, 0, 1)
    return (img[y0, x0] * (1 - fy) * (1 - fx) + img[y0, x0 + 1] * (1 - fy) * fx
            + img[y0 + 1, x0] * fy * (1 - fx) + img[y0 + 1, x0 + 1] * fy * fx)


def rim_width_mm(pmin: np.ndarray, cy: float, cx: float, r_eq: float, mm_px: float, cfg: Config) -> float | None:
    """Median over rays of the distance over which the min-channel value falls from 80 % to 20 % of the rim step."""
    n_rays, step = cfg["mushroom.rays"], cfg["mushroom.ray_step_px"]
    r = np.arange(0.0, r_eq * 1.7 + step, step)
    widths = []
    for ang in np.linspace(0, 2 * math.pi, n_rays, endpoint=False):
        prof = _bilinear(pmin, cy + r * math.sin(ang), cx + r * math.cos(ang))
        inside = np.median(prof[(r >= 0.2 * r_eq) & (r <= 0.6 * r_eq)])
        outside = np.median(prof[(r >= 1.25 * r_eq)])
        stepv = inside - outside
        if stepv < 0.02:
            continue
        level = (prof - outside) / stepv
        hi = np.nonzero(level <= cfg["mushroom.rim_hi"])[0]
        lo = np.nonzero(level <= cfg["mushroom.rim_lo"])[0]
        if hi.size and lo.size and lo[0] >= hi[0]:
            widths.append((r[lo[0]] - r[hi[0]]) * mm_px)
    return float(np.median(widths)) if len(widths) >= n_rays // 2 else None


def cap_components(pmin: np.ndarray, thresh: float, mm_px: float, cfg: Config) -> list[np.ndarray]:
    """Boolean masks (full pmin shape) of components that are compact, cap-sized and sharp-rimmed."""
    binary = (pmin > thresh).astype(np.uint8)
    n, lab, stats, cent = cv2.connectedComponentsWithStats(binary, connectivity=8)
    caps = []
    for i in range(1, n):
        area_px = stats[i, cv2.CC_STAT_AREA]
        diam_mm = 2.0 * math.sqrt(area_px * mm_px * mm_px / math.pi)
        if not cfg["mushroom.diameter_min_mm"] <= diam_mm <= cfg["mushroom.diameter_max_mm"]:
            continue
        comp = lab == i
        cnts, _ = cv2.findContours(comp.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        perim = max(cv2.arcLength(c, True) for c in cnts)
        if perim <= 0 or 4.0 * math.pi * area_px / perim ** 2 < cfg["mushroom.circularity_min"]:
            continue
        width = rim_width_mm(pmin, cent[i][1], cent[i][0], math.sqrt(area_px / math.pi), mm_px, cfg)
        if width is not None and width <= min(cfg["mushroom.rim_mm"], cfg["mushroom.soft_rim_mm"]):
            caps.append(comp)
    return caps


def cap_cover(pmin_full: np.ndarray, sub_box: tuple[int, int, int, int], thresh: float, mm_px: float, sub: int,
              shape: tuple[int, int], cfg: Config) -> tuple[np.ndarray, int]:
    """Per-sub-cell coverage by cap-like components inside the box (sub-cell coordinates r0, r1, c0, c1, exclusive end)."""
    r0, r1, c0, c1 = sub_box
    crop = pmin_full[r0 * sub:r1 * sub, c0 * sub:c1 * sub]
    caps = cap_components(crop, thresh, mm_px, cfg)
    out = np.zeros(shape, np.float32)
    if caps:
        union = np.any(caps, axis=0).astype(np.float32)
        out[r0:r1, c0:c1] = union.reshape(r1 - r0, sub, c1 - c0, sub).mean(axis=(1, 3))
    return out, len(caps)
