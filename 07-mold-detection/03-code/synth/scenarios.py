"""Scenario library. Rates are in px of radius growth per frame."""
import copy

DEFAULT = {
    "n_frames": 30,
    "mycelium_patches": 4,
    "mycelium_growth": 0.5,
    "caps": 0,
    "cap_growth": 0.4,
    "noise_sigma": 0.012,
    "light": {"gain_amp": 0.03, "period": 24.0, "drift": 0.0, "temp_amp": 0.02,
              "temp_drift": 0.0, "phase": 0.0},
    "fog": [],
    "watering": [],
    "events": [],
}

_GREEN_SLOW = {"type": "green", "start": 8, "centre": [210, 170], "growth_rate": 1.6}
_GREEN_FAST = {"type": "green", "start": 6, "centre": [420, 300], "growth_rate": 4.5}
_COBWEB = {"type": "cobweb", "start": 10, "patch": 0, "growth_rate": 5.5}

OVERRIDES = {
    "clean_baseline": {},
    "green_slow": {"events": [_GREEN_SLOW]},
    "green_fast": {"events": [_GREEN_FAST]},
    "cobweb": {"mycelium_patches": 5, "events": [_COBWEB]},
    "lighting_drift_only": {
        "light": {"gain_amp": 0.22, "period": 20.0, "drift": -0.004, "temp_amp": 0.12,
                  "temp_drift": 0.002, "phase": 0.6}},
    "fog_only": {"fog": [{"start": 8, "end": 16, "peak": 0.55},
                         {"start": 22, "end": 26, "peak": 0.35}]},
    "watering_only": {"watering": [{"frame": 9, "depth": 0.45, "decay": 6.0},
                                   {"frame": 21, "depth": 0.35, "decay": 5.0}]},
    "mushroom_growth_only": {"caps": 14, "cap_growth": 0.7, "mycelium_growth": 1.0},
    "mixed": {
        "n_frames": 48, "caps": 8, "mycelium_patches": 5,
        "light": {"gain_amp": 0.10, "period": 24.0, "drift": 0.0, "temp_amp": 0.06,
                  "temp_drift": 0.0, "phase": 1.2},
        "fog": [{"start": 14, "end": 20, "peak": 0.4}],
        "watering": [{"frame": 26, "depth": 0.40, "decay": 6.0}],
        "events": [
            {"type": "green", "start": 12, "centre": [170, 360], "growth_rate": 2.4},
            {"type": "cobweb", "start": 24, "patch": 1, "growth_rate": 5.0},
        ],
    },
}


def names():
    return list(OVERRIDES)


def get(name):
    if name not in OVERRIDES:
        raise KeyError(f"unknown scenario {name!r}; choose from {names()}")
    cfg = copy.deepcopy(DEFAULT)
    ov = copy.deepcopy(OVERRIDES[name])
    for k, v in ov.items():
        if isinstance(v, dict) and isinstance(cfg.get(k), dict):
            cfg[k].update(v)
        else:
            cfg[k] = v
    cfg["name"] = name
    return cfg
