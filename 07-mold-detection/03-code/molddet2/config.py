"""Configuration loader. Every value lives in defaults.yaml (see its tier tags); nothing is hard-coded here."""
from __future__ import annotations

import copy
import json
import math
import pathlib
from dataclasses import dataclass
from typing import Any, Mapping

import yaml

DEFAULTS_PATH = pathlib.Path(__file__).with_name("defaults.yaml")
# Names only (design 6.1): the five values that may be tuned. Values come from defaults.yaml.
TUNED_KEYS = ("green.s_min", "green.f_G", "white.k_w", "region.A_min", "white.g_on")
_RECT_KEYS = ("white_rect", "black_rect", "white2_rect", "black2_rect")


class ConfigError(ValueError):
    """Any invalid configuration; the program refuses to run."""


@dataclass(frozen=True)
class Config:
    """Read-only validated configuration; `cfg["section.key"]` access."""

    data: Mapping[str, Mapping[str, Any]]

    def __getitem__(self, dotted: str) -> Any:
        section, key = dotted.split(".", 1)
        return self.data[section][key]

    def with_values(self, values: Mapping[str, Any]) -> "Config":
        """New Config with dotted overrides, e.g. {"white.k_w": 5}; validated again."""
        over: dict[str, dict] = {}
        for dotted, v in values.items():
            section, key = dotted.split(".", 1)
            over.setdefault(section, {})[key] = v
        return Config(validate(merge(self.data, over)))


def defaults() -> dict:
    return yaml.safe_load(DEFAULTS_PATH.read_text())


def _type_ok(default: Any, value: Any) -> bool:
    if default is None:
        return True  # optional slot (rectangles, paths): validated in validate()
    if isinstance(default, bool):
        return isinstance(value, bool)
    if isinstance(default, (int, float)):
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, type(default))


def merge(base: Mapping, overrides: Mapping) -> dict:
    """Deep merge returning a new dict; unknown sections/keys and wrong types raise."""
    out = copy.deepcopy(dict(base))
    for section, body in overrides.items():
        if section not in base or not isinstance(body, Mapping):
            raise ConfigError(f"unknown config section: {section}")
        for key, value in body.items():
            if key not in base[section]:
                raise ConfigError(f"unknown config key: {section}.{key}")
            if not _type_ok(base[section][key], value):
                raise ConfigError(f"{section}.{key}: expected {type(base[section][key]).__name__}, got {value!r}")
            out[section][key] = copy.deepcopy(value)
    return out


def _rect_inside(rect: Any, size: list, name: str) -> None:
    if not (isinstance(rect, list) and len(rect) == 4):
        raise ConfigError(f"{name}: expected [x0, y0, x1, y1]")
    x0, y0, x1, y1 = rect
    if not (0 <= x0 < x1 <= size[0] and 0 <= y0 < y1 <= size[1]):
        raise ConfigError(f"{name} must lie inside the {size[0]}x{size[1]} frame")


def _positive(d: Mapping, section: str, keys: tuple[str, ...]) -> None:
    for k in keys:
        if not d[section][k] > 0:
            raise ConfigError(f"{section}.{k} must be positive")


def validate(data: dict) -> dict:
    """Range and consistency checks. Frame counts are exempt from any 'on > off' rule (review L1)."""
    out = copy.deepcopy(data)
    size = out["input"]["expected_size"]
    g = out["grid"]
    if g["subcell_px"] <= 0 or g["subcells_per_cell"] <= 0:
        raise ConfigError("grid.subcell_px and grid.subcells_per_cell must be positive")
    _rect_inside(g["roi"], size, "grid.roi")
    for r in g["mask_rects"]:
        _rect_inside(r, size, "grid.mask_rects entry")
    c = out["card"]
    if c["mode"] not in ("card", "global"):
        raise ConfigError("card.mode must be 'card' or 'global'")
    for k in _RECT_KEYS:
        if c[k] is not None:
            _rect_inside(c[k], size, f"card.{k}")
    if c["mode"] == "card" and (c["white_rect"] is None or c["black_rect"] is None):
        raise ConfigError("card.white_rect and card.black_rect are required when card.mode is 'card'")
    if not 0 <= c["trim"] < 0.5:
        raise ConfigError("card.trim must be in [0, 0.5)")
    gr = out["green"]
    if not 0 < gr["s_min"] < 1 or not 0 < gr["f_G"] <= 1:
        raise ConfigError("green.s_min must be in (0,1) and green.f_G in (0,1]")
    if not 0 <= gr["hue_lo"] < gr["hue_hi"] <= 360 or not 0 <= gr["v_lo"] < gr["v_hi"] <= 1:
        raise ConfigError("green hue/value ranges are inconsistent")
    for sec, key in (("green", "off_factor"), ("white", "off_factor"), ("region", "off_factor")):
        if not 0 < out[sec][key] < 1:
            raise ConfigError(f"{sec}.{key} must be in (0,1)")
    if out["white"]["alarm_policy"] not in ("watch_only", "alarm"):
        raise ConfigError("white.alarm_policy must be 'watch_only' or 'alarm'")
    _positive(out, "white", ("k_w", "g_on", "sigma_floor"))
    _positive(out, "region", ("A_min", "half_window_h", "min_points", "cover_top_fraction"))
    _positive(out, "starvation", ("min_points",))
    if out["region"]["cover_top_fraction"] > 1:
        raise ConfigError("region.cover_top_fraction must be in (0, 1]")
    _positive(out, "geometry", ("bed_width_mm",))
    _positive(out, "pixel", ("gamma",))
    r = out["references"]
    if not 0 < r["short_h"] <= r["gate_h"] <= r["ring_h"] or not r["rolling_lo_h"] < r["rolling_hi_h"] <= r["rolling_ext_h"] <= r["ring_h"]:
        raise ConfigError("references windows must satisfy short<=gate<=ring and rolling_lo<rolling_hi<=ext<=ring")
    if out["region"]["span_min_h"] > out["region"]["span_max_h"]:
        raise ConfigError("region.span_min_h must not exceed region.span_max_h")
    if out["gates"]["lighting_ratio"] <= 1 or out["gates"]["gross_ratio"] <= out["gates"]["lighting_ratio"]:
        raise ConfigError("gates.lighting_ratio > 1 and gates.gross_ratio > gates.lighting_ratio required")
    return out


def load_config(path: str | pathlib.Path | None = None, overrides: Mapping | None = None) -> Config:
    """Packaged defaults, overlaid by an optional YAML/JSON file, then by optional dotted overrides."""
    user: Mapping = {}
    if path is not None:
        p = pathlib.Path(path)
        if not p.is_file():
            raise ConfigError(f"config file not found: {p}")
        try:
            user = (json.loads(p.read_text()) if p.suffix == ".json" else yaml.safe_load(p.read_text())) or {}
        except (yaml.YAMLError, json.JSONDecodeError) as exc:
            raise ConfigError(f"cannot parse {p}: {exc}") from exc
    if not isinstance(user, Mapping):
        raise ConfigError(f"{path}: top level must be a mapping of sections")
    cfg = Config(validate(merge(defaults(), user)))
    return cfg.with_values(overrides) if overrides else cfg


def ln(x: float) -> float:
    return math.log(x)
