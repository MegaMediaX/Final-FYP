"""Connected regions, linear-light coverage, area in mm2 and growth without tracking (design 5.1-5.3)."""
from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

from .config import Config
from .refstore import HOUR, Ring

DAY = 86400.0


def components(mask: np.ndarray) -> tuple[np.ndarray, int]:
    """4-connected components of a boolean sub-cell mask; label 0 is background."""
    n, lab = cv2.connectedComponents(mask.astype(np.uint8), connectivity=4)
    return lab.astype(np.int32), n - 1


def dilate1(mask: np.ndarray) -> np.ndarray:
    """Dilation by one sub-cell (3 x 3), so the partly covered leading edge counts (design 5.1)."""
    return cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)


def theil_sen(t: np.ndarray, y: np.ndarray) -> float:
    """Median of pairwise slopes (units of y per unit of t); NaN for fewer than 2 distinct times."""
    if len(t) < 2:
        return float("nan")
    i, j = np.triu_indices(len(t), 1)
    dt = t[j] - t[i]
    ok = dt != 0
    return float(np.median((y[j] - y[i])[ok] / dt[ok])) if ok.any() else float("nan")


def valid_axis(x, pauses=()):
    """Valid-time axis (v2.2 C2): `x` (epoch s) minus the time spent inside watering pauses `[[a, b], ...]` before it,
    so a rate window of 12 h means 12 h of analysable time and spans the expected watering gaps."""
    out = np.asarray(x, float).copy()
    for a, b in pauses:
        out -= np.clip(np.asarray(x, float), a, b) - a
    return out


def history_index(ring: Ring, t: float, cfg: Config, pauses=()) -> np.ndarray:
    """Ring entries inside the last two half windows (on the valid-time axis when there are pauses)."""
    span = 2 * cfg["region.half_window_h"] * HOUR
    if not len(pauses):
        return np.nonzero(ring.t >= t - span - 1e-6)[0]
    return np.nonzero(valid_axis(ring.t, pauses) >= float(valid_axis(t, pauses)) - span - 1e-6)[0]


def slope_per_day(ts: np.ndarray, a: np.ndarray, lo: float, hi: float, min_points: int, closed_hi: bool = True,
                  axis: np.ndarray | None = None) -> float:
    """Slope in area units per real day over the points whose `axis` value (default: the time) is in [lo, hi]."""
    ax = ts if axis is None else axis
    sel = (ax >= lo) & ((ax <= hi) if closed_hi else (ax < hi))
    return theil_sen(ts[sel] / DAY, a[sel]) if sel.sum() >= min_points else float("nan")


def growth(ts: np.ndarray, a: np.ndarray, t: float, cfg: Config, pauses=()) -> tuple[float, float, float]:
    """G1 (t-24h..t-12h), G2 (t-12h..t) and the 24 h slope, all in area units per day (design 5.3).
    With `pauses` the windows are measured on the valid-time axis (v2.2 C2); slopes stay per real day."""
    half, n = cfg["region.half_window_h"] * HOUR, cfg["region.min_points"]
    ax, tn = (None, t) if not len(pauses) else (valid_axis(ts, pauses), float(valid_axis(t, pauses)))
    g1 = slope_per_day(ts, a, tn - 2 * half, tn - half, n, closed_hi=False, axis=ax)
    g2 = slope_per_day(ts, a, tn - half, tn, n, axis=ax)
    return g1, g2, slope_per_day(ts, a, tn - 2 * half, tn, n, axis=ax)


def sustained(g1: float, g2: float, g_on: float) -> bool:
    return bool(np.isfinite(g1) and np.isfinite(g2) and min(g1, g2) >= g_on)


@dataclass
class Region:
    rule: str                      # "green" | "white"
    mask: np.ndarray               # (SR, SC) the component
    support: np.ndarray            # component dilated by one sub-cell
    cover: np.ndarray              # (SR, SC) coverage 0..1 now (zero outside support)
    area: float                    # mm2 now
    ts: np.ndarray                 # history times (epoch s)
    hist: np.ndarray               # area history mm2
    g1: float = float("nan")
    g2: float = float("nan")
    g24: float = float("nan")
    diffuse: float | None = None   # mm2 of the non-cap remainder (fruiting white only)
    diffuse_g: tuple[float, float, float] | None = None
    n_caps: int = 0
    w: np.ndarray | None = None
    machine_id: int = 0
    state: int = 0
    label: str = "CLEAR"
    extra: dict = field(default_factory=dict)

    @property
    def n_sub(self) -> int:
        return int(self.mask.sum())


def _area_series(cover: np.ndarray, support: np.ndarray, a: np.ndarray) -> np.ndarray:
    return (cover * (a * support)[None]).sum(axis=(1, 2))


def white_cover_stack(ring: Ring, idx: np.ndarray, anchor: np.ndarray, w: np.ndarray, bm_ref: np.ndarray) -> np.ndarray:
    """f(s,tau): median over channels of clip((m_c - anchor_c)/(w_c - anchor_c), 0, 1), bed-change corrected."""
    m = ring.m[idx] * (bm_ref[None] / np.maximum(ring.bm[idx], 1e-6))[:, None, None, :]
    denom = w[None, None, :] - anchor
    good = denom > 0.02
    ratio = np.where(good[None], (m - anchor[None]) / np.where(good, denom, 1.0)[None], np.nan)
    ratio = np.clip(ratio, 0.0, 1.0)
    with np.errstate(all="ignore"):
        f = np.nanmedian(ratio, axis=-1)
    f = np.where(np.isfinite(f), f, 0.0)
    return f * ring.valid[idx]


def region_colour(m_now: np.ndarray, d: np.ndarray, mask: np.ndarray, frac: float) -> np.ndarray:
    """w: median colour of the most-brightened share of the region (or its brightest sub-cell)."""
    ys, xs = np.nonzero(mask)
    n = max(int(np.ceil(frac * len(ys))), 1) if len(ys) >= 4 else 1
    order = np.argsort(-np.nan_to_num(d[ys, xs], nan=-1e9))[:n]
    return np.median(m_now[ys[order], xs[order]], axis=0)


def build_white_regions(active: np.ndarray, cand: np.ndarray, ring: Ring, anchor_eff: np.ndarray, bm_ref: np.ndarray,
                        d: np.ndarray, area: np.ndarray, t: float, cfg: Config, min_area: float = 0.0,
                        pauses=()) -> list[Region]:
    """White regions of `active | cand` components with at least `min_area` mm2 (cand only matters for caps)."""
    lab, n = components(active | cand)
    idx = history_index(ring, t, cfg, pauses)
    m_now = ring.m[-1] * (bm_ref / np.maximum(ring.bm[-1], 1e-6))
    out = []
    for i in range(1, n + 1):
        mask = lab == i
        if not (mask & active).any() and area[mask].sum() < min_area:
            continue
        w = region_colour(m_now, d, mask, cfg["region.cover_top_fraction"])
        sup = dilate1(mask)
        cover = white_cover_stack(ring, idx, anchor_eff, w, bm_ref)
        hist = _area_series(cover, sup, area)
        g = growth(ring.t[idx], hist, t, cfg, pauses)
        out.append(Region("white", mask, sup, cover[-1] * sup, float(hist[-1]), ring.t[idx], hist, *g, w=w))
    return out


def build_green_regions(active: np.ndarray, ring: Ring, area: np.ndarray, t: float, cfg: Config,
                        pauses=()) -> list[Region]:
    lab, n = components(active)
    idx = history_index(ring, t, cfg, pauses)
    cover_all = ring.fg[idx] * ring.valid[idx]
    out = []
    for i in range(1, n + 1):
        mask = lab == i
        sup = dilate1(mask)
        hist = _area_series(cover_all, sup, area)
        g = growth(ring.t[idx], hist, t, cfg, pauses)
        out.append(Region("green", mask, sup, cover_all[-1] * sup, float(hist[-1]), ring.t[idx], hist, *g))
    return out


def set_diffuse(reg: Region, ring: Ring, area: np.ndarray, t: float, cfg: Config, pauses=()) -> None:
    """A_diffuse(C,tau) = A(C,tau) - area of cap-like coverage, recomputed from stored frames (design 5.4)."""
    idx = np.nonzero(np.isin(ring.t, reg.ts))[0]
    caps = _area_series(ring.cap[idx], reg.support, area)
    diff = np.maximum(reg.hist - caps, 0.0)
    reg.diffuse = float(diff[-1])
    reg.diffuse_g = growth(reg.ts, diff, t, cfg, pauses)
