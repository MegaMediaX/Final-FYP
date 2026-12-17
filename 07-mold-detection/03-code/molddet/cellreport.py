"""Per-cell summary statistics over the sub-cells of each cell."""
from __future__ import annotations

import warnings

import numpy as np


def _per_cell(arr: np.ndarray, valid: np.ndarray, k: int) -> np.ndarray:
    nr, nc = valid.shape[0] // k, valid.shape[1] // k
    a = np.where(valid.reshape(*valid.shape, *([1] * (arr.ndim - 2))), arr, np.nan)
    a = a[: nr * k, : nc * k].reshape(nr, k, nc, k, *arr.shape[2:])
    a = np.moveaxis(a, 2, 1)                                  # (nr, nc, k, k, ...)
    return a.reshape(nr, nc, k * k, *arr.shape[2:])


def cell_median(arr: np.ndarray, valid: np.ndarray, k: int) -> np.ndarray:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmedian(_per_cell(arr, valid, k), axis=2)


def cell_max(arr: np.ndarray, valid: np.ndarray, k: int) -> np.ndarray:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmax(_per_cell(arr, valid, k), axis=2)
