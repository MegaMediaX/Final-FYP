"""Baseline collection and construction (design 1.5)."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

import numpy as np

from .config import Config
from .reference import bed_median
from .scoring import log_ratio


@dataclass(frozen=True)
class Sample:
    """One quality-passed frame that contributes to a baseline."""
    m: np.ndarray       # (SR, SC, 3) card units (card mode) or raw linear (global mode)
    tex: np.ndarray     # (SR, SC)
    valid: np.ndarray   # (SR, SC)
    tau: float
    gains: np.ndarray   # (3,)
    veil: float


@dataclass(frozen=True)
class Baseline:
    B: np.ndarray       # (SR, SC, 3)
    tex: np.ndarray     # (SR, SC) T_B
    noise: np.ndarray   # (SR, SC) nB = 1.4826 * MAD of min_c L over baseline frames
    valid: np.ndarray   # (SR, SC)
    gains: np.ndarray   # (3,) g_base
    tau: float
    veil: float
    n_frames: int
    set_at: dt.datetime


def _normalised(samples: tuple[Sample, ...], mode: str) -> tuple[np.ndarray, np.ndarray]:
    """Stack of m per frame. Global mode: divide each frame by its bed median (per channel),
    then rescale by the median bed level, so frame-to-frame gain does not blur the baseline."""
    ms = np.stack([s.m for s in samples]).astype(np.float64)
    if mode == "card":
        return ms, np.ones(3)
    meds = np.stack([bed_median(s.m, s.valid) for s in samples])
    meds = np.maximum(meds, 1e-9)
    return ms / meds[:, None, None, :], np.median(meds, axis=0)


def build_baseline(samples: tuple[Sample, ...], cfg: Config, mode: str, set_at: dt.datetime) -> Baseline:
    eps = cfg["pixel.eps"]
    ms, ref = _normalised(samples, mode)
    B = (np.median(ms, axis=0) * ref).astype(np.float32)
    valid_stack = np.stack([s.valid for s in samples])
    valid = valid_stack.mean(axis=0) >= 0.5
    Ls = []
    for m, s in zip(ms * ref, samples):
        L = log_ratio(m, B, eps)
        o = np.median(L[s.valid], axis=0) if mode == "global" and s.valid.any() else 0.0
        Ls.append((L - o).min(axis=-1))
    stack = np.stack(Ls)
    mad = np.median(np.abs(stack - np.median(stack, axis=0)), axis=0)
    return Baseline(
        B=B,
        tex=np.median(np.stack([s.tex for s in samples]), axis=0).astype(np.float32),
        noise=(1.4826 * mad).astype(np.float32),
        valid=valid,
        gains=np.median(np.stack([s.gains for s in samples]), axis=0),
        tau=float(np.median([s.tau for s in samples])),
        veil=float(np.median([s.veil for s in samples])),
        n_frames=len(samples),
        set_at=set_at,
    )
