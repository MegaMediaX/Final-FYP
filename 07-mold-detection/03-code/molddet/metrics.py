"""Evaluation metrics against grid ground truth (design 5.1). Arrays are (T, R, C)."""
from __future__ import annotations

import numpy as np


def onset_frames(truth: np.ndarray) -> np.ndarray:
    """First frame index at which each cell is truly positive; -1 if never."""
    any_pos = truth.any(axis=0)
    return np.where(any_pos, truth.argmax(axis=0), -1)


def confusion(pred: np.ndarray, truth: np.ndarray, ok_mask: np.ndarray, grace_frames: int) -> dict:
    """Counts over (cell, OK-frame) pairs. A truly positive cell still inside
    `grace_frames` after its onset is not counted as a miss."""
    onset = onset_frames(truth)
    t_idx = np.arange(truth.shape[0])[:, None, None]
    in_grace = truth & (onset[None] >= 0) & (t_idx < onset[None] + grace_frames)
    use = ok_mask[:, None, None]
    tp = int((pred & truth & use).sum())
    fp = int((pred & ~truth & use).sum())
    fn = int((~pred & truth & ~in_grace & use).sum())
    return {"tp": tp, "fp": fp, "fn": fn}


def prf(tp: int, fp: int, fn: int):
    p = tp / (tp + fp) if tp + fp else None
    r = tp / (tp + fn) if tp + fn else None
    f = 2 * p * r / (p + r) if p and r else (0.0 if p is not None and r is not None else None)
    return p, r, f


def delay_hours(pred: np.ndarray, onset: np.ndarray, times_h: np.ndarray) -> list[float | None]:
    """Per positive cell: first flagged time at or after its onset minus the onset time (None if never)."""
    out = []
    for r, c in zip(*np.nonzero(onset >= 0)):
        on = int(onset[r, c])
        hit = np.nonzero(pred[on:, r, c])[0]
        out.append(float(times_h[on + hit[0]] - times_h[on]) if hit.size else None)
    return out


def false_alarm_transitions(pred: np.ndarray, never_mold: np.ndarray, ok_mask: np.ndarray) -> int:
    """Distinct CLEAR->FLAGGED transitions in cells that never contain mold."""
    p = pred[ok_mask] & never_mold[None]
    rises = p[1:] & ~p[:-1]
    return int(rises.sum() + p[0].sum()) if len(p) else 0


def event_delays(pred: np.ndarray, present: np.ndarray, start_frame: int, times_h: np.ndarray) -> float | None:
    """Hours from event start to the first flag in any cell the event has touched so far."""
    touched = np.maximum.accumulate(present, axis=0)
    hit = np.nonzero((pred & touched).any(axis=(1, 2)) & (np.arange(len(times_h)) >= start_frame))[0]
    return float(times_h[hit[0]] - times_h[start_frame]) if hit.size else None


def percentile(values: list, q: float) -> float | None:
    vals = [v for v in values if v is not None]
    return float(np.percentile(vals, q)) if vals else None
