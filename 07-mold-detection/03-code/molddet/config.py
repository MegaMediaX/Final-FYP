"""Configuration: every tunable parameter lives here, nothing is hard-coded elsewhere.

Defaults follow design.md section 2. A user file (YAML or JSON) overrides any subset.
Deviation from the design: `reference.mode` defaults to `global` (the design default
`card` cannot validate without card rectangles).
"""
from __future__ import annotations

import copy
import json
import pathlib
from dataclasses import dataclass
from typing import Any, Mapping

import yaml


class ConfigError(ValueError):
    """Raised for any invalid configuration; the program refuses to run."""


DEFAULTS: dict[str, dict[str, Any]] = {
    "input": {
        "photos_dir": "photos",
        "cameras": ["CAM1"],
        "filename_regex": r"^(CAM\d)_(\d{8}_\d{6})\.jpg$",
        "ignore_regex": r"^latest_",
        "events_file": "events.csv",
        "poll_seconds": 30,
        "expected_size": [640, 480],
        # extension for index-named frames (synthetic data): frame_0007.jpg
        "index_regex": r"^frame_(\d+)\.jpg$",
        "index_camera": "CAM1",
        "index_interval_hours": 1.0,
        "index_epoch": "2026-01-01 00:00:00",
    },
    "grid": {
        "roi": [0, 0, 640, 480],
        "subcell_px": 16,
        "subcells_per_cell": 5,
        "exclude_cells": [],
        "mask_rects": [],
    },
    "pixel": {
        "gamma": 2.2,
        "clip_level": 250,
        "dark_level": 8,
        "max_clip_frac": 0.05,
        "max_dark_frac": 0.5,
        "eps": 0.01,
    },
    "reference": {
        "mode": "global",
        "white_rect": None,
        "black_rect": None,
        "trim": 0.10,
        "gain_max_ratio": 2.0,
    },
    "quality": {
        "tint_max": 0.30,
        "fog_veil_delta": 0.06,
        "fog_contrast_drop": 0.35,
        "min_valid_frac": 0.7,
        "global_jump": 0.15,
        "global_frac": 0.5,
        "max_consecutive_global": 6,
        "dark_frame_level": 0.02,
        "dark_white_patch": 0.05,
        "duplicate_eps": 1e-4,
    },
    "baseline": {"n_frames": 6, "max_hours": 12},
    "rate": {"window_hours": 12, "min_points": 5},
    "green": {
        "gs_on": 0.20, "gs_off": 0.12, "abs_margin": 0.05,
        "cell_area_on": 0.08, "cell_area_off": 0.04, "n_on": 3, "n_off": 6,
    },
    "white": {
        "e_on": 0.25, "e_off": 0.15, "rate_on": 0.15, "noise_k": 4, "abs_min": 0.35,
        "cell_area_on": 0.20, "cell_growth_on": 0.20, "cell_area_off": 0.10,
        "n_on": 4, "n_off": 6,
    },
    "persistence": {"min_on_hours": 2},
    "cell": {"min_valid_frac": 0.6},
    "stage": {"case_run_days": 7, "case_run_factor": 1.5, "pinning_day": 7},
    "mushroom": {"blob_max_subcells": 9, "dT_min": 0.34},
    "watering": {"suppress_hours": 3},
    "alarm": {"min_cells": 1, "latch": True, "stale_hours": 3},
    "output": {
        "dir": "mold_out", "annotate_every": 1,
        "keep_annotated_days": 30, "debug_subcells": False,
    },
}

_ON_OFF_PAIRS = (
    ("green", "gs_on", "gs_off"),
    ("green", "cell_area_on", "cell_area_off"),
    ("white", "e_on", "e_off"),
    ("white", "cell_area_on", "cell_area_off"),
)


@dataclass(frozen=True)
class Config:
    """Read-only view of a validated configuration; `cfg["section.key"]` access."""

    data: Mapping[str, Mapping[str, Any]]

    def __getitem__(self, dotted: str) -> Any:
        section, key = dotted.split(".", 1)
        return self.data[section][key]


def _check_type(path: str, default: Any, value: Any) -> None:
    if default is None:
        if value is not None and not (isinstance(value, list) and len(value) == 4):
            raise ConfigError(f"{path}: expected null or [x0, y0, x1, y1]")
        return
    if isinstance(default, bool):
        ok = isinstance(value, bool)
    elif isinstance(default, (int, float)):
        ok = isinstance(value, (int, float)) and not isinstance(value, bool)
    else:
        ok = isinstance(value, type(default))
    if not ok:
        raise ConfigError(f"{path}: expected {type(default).__name__}, got {value!r}")


def merge(defaults: Mapping, overrides: Mapping) -> dict:
    """Deep merge returning a new dict; unknown sections/keys and wrong types raise."""
    out = copy.deepcopy(dict(defaults))
    for section, body in overrides.items():
        if section not in defaults or not isinstance(body, Mapping):
            raise ConfigError(f"unknown config section: {section}")
        for key, value in body.items():
            if key not in defaults[section]:
                raise ConfigError(f"unknown config key: {section}.{key}")
            _check_type(f"{section}.{key}", defaults[section][key], value)
            out[section][key] = copy.deepcopy(value)
    return out


def _snap16(v: float, px: int) -> int:
    return int(round(v / px)) * px


def _rect_inside(rect: list, size: list, name: str) -> None:
    x0, y0, x1, y1 = rect
    if not (0 <= x0 < x1 <= size[0] and 0 <= y0 < y1 <= size[1]):
        raise ConfigError(f"{name} must lie inside the {size[0]}x{size[1]} frame")


def validate(data: dict) -> dict:
    """Range and consistency checks; returns a new dict with the ROI snapped."""
    out = copy.deepcopy(data)
    for section, lo, hi in _ON_OFF_PAIRS:
        if not out[section][lo] > out[section][hi]:
            raise ConfigError(f"{section}.{lo} must be greater than {section}.{hi}")
    px = out["grid"]["subcell_px"]
    if px <= 0 or out["grid"]["subcells_per_cell"] <= 0:
        raise ConfigError("grid.subcell_px and subcells_per_cell must be positive")
    out["grid"]["roi"] = [_snap16(v, px) for v in out["grid"]["roi"]]
    size = out["input"]["expected_size"]
    _rect_inside(out["grid"]["roi"], size, "grid.roi")
    for rect in out["grid"]["mask_rects"]:
        _rect_inside(rect, size, "grid.mask_rects entry")
    ref = out["reference"]
    if ref["mode"] not in ("card", "global"):
        raise ConfigError("reference.mode must be 'card' or 'global'")
    if ref["mode"] == "card":
        for name in ("white_rect", "black_rect"):
            if ref[name] is None:
                raise ConfigError(f"reference.{name} is required in card mode")
            _rect_inside(ref[name], size, f"reference.{name}")
    if not 0 <= ref["trim"] < 0.5:
        raise ConfigError("reference.trim must be in [0, 0.5)")
    if out["rate"]["min_points"] < 2 or out["baseline"]["n_frames"] < 1:
        raise ConfigError("rate.min_points >= 2 and baseline.n_frames >= 1 required")
    return out


def load_config(path: str | pathlib.Path | None) -> Config:
    """Load defaults, overlay an optional YAML/JSON file, validate."""
    overrides: Mapping = {}
    if path is not None:
        p = pathlib.Path(path)
        if not p.is_file():
            raise ConfigError(f"config file not found: {p}")
        text = p.read_text()
        try:
            overrides = json.loads(text) if p.suffix == ".json" else yaml.safe_load(text)
        except (yaml.YAMLError, json.JSONDecodeError) as exc:
            raise ConfigError(f"cannot parse {p}: {exc}") from exc
        overrides = overrides or {}
    return Config(validate(merge(DEFAULTS, overrides)))
