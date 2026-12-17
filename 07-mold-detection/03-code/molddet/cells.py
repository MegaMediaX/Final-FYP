"""Cell aggregation and the per-cell persistence/hysteresis state machine (design 1.10, 1.11)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .features import cell_valid_counts

CLEAR, WATCH, FLAGGED = 0, 1, 2


def aggregate(active: np.ndarray, valid: np.ndarray, k: int, min_valid_frac: float):
    """Affected area per cell = active valid sub-cells / valid sub-cells; NaN if UNKNOWN."""
    nr, nc = valid.shape[0] // k, valid.shape[1] // k
    n_valid = cell_valid_counts(valid, k)
    n_act = cell_valid_counts(active & valid, k)
    known = n_valid >= min_valid_frac * k * k
    area = np.where(known, n_act / np.maximum(n_valid, 1), np.nan)
    return area[:nr, :nc], n_valid, known


@dataclass(frozen=True)
class Machine:
    state: np.ndarray    # int (R, C)
    k: np.ndarray        # consecutive ON frames
    m: np.ndarray        # consecutive OFF frames
    first: np.ndarray    # hours of the first ON frame of the current run (NaN if none)
    since: np.ndarray    # hours when FLAGGED was entered (NaN if not flagged)


def new_machine(shape: tuple[int, int]) -> Machine:
    return Machine(np.zeros(shape, int), np.zeros(shape, int), np.zeros(shape, int),
                   np.full(shape, np.nan), np.full(shape, np.nan))


def step(mach: Machine, on_ev: np.ndarray, off_ev: np.ndarray, known: np.ndarray, t_hours: float,
         n_on: int, n_off: int, min_on_hours: float) -> Machine:
    """Advance every cell by one OK frame; cells that are not `known` are frozen."""
    st, k, m, first, since = mach.state, mach.k, mach.m, mach.first, mach.since
    clear_on = known & (st == CLEAR) & on_ev
    watch_on = known & (st == WATCH) & on_ev
    watch_off = known & (st == WATCH) & ~on_ev
    flag_off = known & (st == FLAGGED) & off_ev
    flag_keep = known & (st == FLAGGED) & ~off_ev

    k2 = np.where(clear_on, 1, np.where(watch_on, k + 1, np.where(watch_off, 0, k)))
    first2 = np.where(clear_on, t_hours, np.where(watch_off, np.nan, first))
    promote = (clear_on | watch_on) & (k2 >= n_on) & ((t_hours - first2) >= min_on_hours)
    m2 = np.where(flag_off, m + 1, np.where(flag_keep | promote, 0, m))
    release = flag_off & (m2 >= n_off)

    st2 = np.where(clear_on | watch_on, WATCH, np.where(watch_off, CLEAR, st))
    st2 = np.where(promote, FLAGGED, np.where(release, CLEAR, st2))
    since2 = np.where(promote, t_hours, np.where(release, np.nan, since))
    reset = release
    return Machine(st2, np.where(reset, 0, k2), np.where(reset, 0, m2),
                   np.where(reset, np.nan, first2), since2)


def combined_labels(green: np.ndarray, white: np.ndarray, white_ever: np.ndarray,
                    known: np.ndarray, n_mushroom: np.ndarray) -> np.ndarray:
    """One display label per cell (design 1.11)."""
    lab = np.full(green.shape, "CLEAR", dtype=object)
    lab[n_mushroom > 0] = "PROBABLE_MUSHROOM"
    lab[(green == WATCH) | (white == WATCH)] = "WATCH"
    lab[white == FLAGGED] = "WHITE_ANOMALY"
    lab[green == FLAGGED] = "GREEN_MOLD"
    lab[(green == FLAGGED) & white_ever] = "TRICHODERMA_CONFIRMED"
    lab[~known] = "UNKNOWN"
    return lab
