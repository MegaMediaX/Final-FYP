"""Ring buffer of OK-frame sub-cell data and the rolling references (design 2.3, 5.2). Immutable."""
from __future__ import annotations

import warnings
from dataclasses import dataclass

import numpy as np

from .config import Config

HOUR = 3600.0


@dataclass(frozen=True)
class Ring:
    t: np.ndarray        # (N,) UTC epoch seconds
    m: np.ndarray        # (N, SR, SC, 3) card units (linear)
    valid: np.ndarray    # (N, SR, SC)
    fg: np.ndarray       # (N, SR, SC) green pixel fraction
    cap: np.ndarray      # (N, SR, SC) cap-like coverage (fruiting stage), else 0
    bm: np.ndarray       # (N, 3) bed median of m over valid sub-cells
    card: np.ndarray     # (N, 5) W_r, W_g, W_b, veil, tint (NaN rows when no healthy card)

    def __len__(self) -> int:
        return len(self.t)


def empty_ring(shape: tuple[int, int]) -> Ring:
    sr, sc = shape
    return Ring(np.zeros(0), np.zeros((0, sr, sc, 3), np.float32), np.zeros((0, sr, sc), bool),
                np.zeros((0, sr, sc), np.float32), np.zeros((0, sr, sc), np.float32),
                np.zeros((0, 3), np.float32), np.zeros((0, 5), np.float64))


def bed_median(m: np.ndarray, valid: np.ndarray, exclude: np.ndarray | None = None) -> np.ndarray:
    use = valid if exclude is None else valid & ~exclude
    use = use if use.any() else valid
    return np.median(m[use], axis=0) if use.any() else np.ones(3)


def append(ring: Ring, t: float, m: np.ndarray, valid: np.ndarray, fg: np.ndarray, cap: np.ndarray,
           card_row: np.ndarray, cfg: Config) -> Ring:
    """New ring with one OK frame added and everything older than references.ring_h dropped."""
    bm = bed_median(m, valid)
    keep = ring.t >= t - cfg["references.ring_h"] * HOUR
    return Ring(
        np.concatenate([ring.t[keep], [t]]),
        np.concatenate([ring.m[keep], m[None]]), np.concatenate([ring.valid[keep], valid[None]]),
        np.concatenate([ring.fg[keep], fg[None]]), np.concatenate([ring.cap[keep], cap[None]]),
        np.concatenate([ring.bm[keep], bm[None].astype(np.float32)]),
        np.concatenate([ring.card[keep], card_row[None]]),
    )


def window(ring: Ring, lo_t: float, hi_t: float) -> np.ndarray:
    """Indices of ring frames with lo_t <= t <= hi_t."""
    return np.nonzero((ring.t >= lo_t) & (ring.t <= hi_t))[0]


def _median_ref(ring: Ring, idx: np.ndarray) -> np.ndarray:
    """Per-sub-cell median of m over `idx`; NaN where valid in fewer than half of the frames."""
    m = np.where(ring.valid[idx][..., None], ring.m[idx], np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        ref = np.nanmedian(m, axis=0)
    enough = ring.valid[idx].sum(axis=0) * 2 >= len(idx)
    return np.where(enough[..., None], ref, np.nan).astype(np.float32)


def short_reference(ring: Ring, t: float, cfg: Config) -> np.ndarray | None:
    idx = window(ring, t - cfg["references.short_h"] * HOUR, t)
    return _median_ref(ring, idx) if len(idx) >= cfg["references.short_min_frames"] else None


def rolling_reference(ring: Ring, t: float, cfg: Config) -> tuple[np.ndarray, float] | None:
    """R(s,t): frames in [t-48h, t-24h], at least min_frames, else extended back to 72 h, else None.
    Returns (reference, median age in hours)."""
    n_min, hi_edge = cfg["references.min_frames"], t - cfg["references.rolling_lo_h"] * HOUR
    for back in (cfg["references.rolling_hi_h"], cfg["references.rolling_ext_h"]):
        idx = window(ring, t - back * HOUR, hi_edge)
        if len(idx) >= n_min:
            return _median_ref(ring, idx), float((t - np.median(ring.t[idx])) / HOUR)
    return None


def gate_reference(ring: Ring, t: float, cfg: Config, hist=()) -> dict | None:
    """24 h gate reference: medians of card white, veil, tint over every healthy-card reading in `hist` (v2.1 item 4:
    suppressed frames included, so the daily cycle is not phase-biased); rows of the ring are the fallback."""
    lo = t - cfg["references.gate_h"] * HOUR
    rows = np.array([h[1:] for h in hist if lo <= h[0] <= t], np.float64).reshape(-1, 5)
    if len(rows) < cfg["references.short_min_frames"]:
        idx = window(ring, lo, t)
        rows = ring.card[idx][np.isfinite(ring.card[idx, 0])] if len(idx) else rows[:0]
    if len(rows) < cfg["references.short_min_frames"]:
        return None
    return {"white": np.median(rows[:, :3], axis=0), "veil": float(np.median(rows[:, 3])),
            "tint": float(np.median(rows[:, 4]))}


def hist_add(hist: list, t: float, row: np.ndarray, cfg: Config) -> list:
    """New card-reading history: [t, W_r, W_g, W_b, veil, tint] rows of the last gate_h hours."""
    lo = t - cfg["references.gate_h"] * HOUR
    return [h for h in hist if h[0] >= lo] + [[t, *[float(x) for x in row]]]


def card_row(white: np.ndarray | None, veil: float | None, tint: float | None) -> np.ndarray:
    if white is None:
        return np.full(5, np.nan)
    return np.array([*white, veil, tint], np.float64)
