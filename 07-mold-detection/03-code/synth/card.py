"""v2b: black/white reference card painted into synthetic frames (design-v2 2.1, 2.2).

The card sits at bed level inside grid cell r5c3 (bottom, central width). Per camera the board and the two patches
are fixed pixel rectangles (CAM2 is shifted a few px, as a second physical rig would be). It is lit exactly like the
bed: it receives the lighting gain/colour cycle, the white-balance wander and the exposure (AE) steps, then fog veil,
blur and sensor noise. It is NOT darkened by watering (it stays dry).

Albedos are *encoded* values at unit gain (the synthetic bed is built in the same encoded space and the detector
linearises with gamma 2.2): white patch 0.66 (about 168/255, inside the design's 160-180 exposure plan), black 0.16
(linear contrast about 22, well above the health limit of 3), board border mid grey. Assumption, not a measurement.

Faults (card spec "faults", all with known frames, see card_truth):
  dirty   - from `start`, over `ramp` frames the white patch yellows (blue and a little green lost) and gets
            brown blotches; stays dirty (needs cleaning).
  shadow  - for `dur` frames from `start` the left half of the white patch is shadowed by `depth` (soft edge).
  removed - for `dur` frames from `start` the card is gone and the bare bed shows in its place.
"""
from __future__ import annotations

import functools

import numpy as np
import yaml

from .bed import fbm

WHITE_ALBEDO = 0.66
BLACK_ALBEDO = 0.16
BORDER_ALBEDO = 0.34
BOARDS = {  # x0, y0, x1, y1 (exclusive); patches keep >= 6 px from the board edge and 12 px apart
    "CAM1": {"board": (248, 408, 320, 472), "white": (254, 416, 278, 464), "black": (290, 416, 314, 464)},
    "CAM2": {"board": (242, 402, 314, 466), "white": (248, 410, 272, 458), "black": (284, 410, 308, 458)},
    # v3 streams (three further rigs, each slightly different)
    "CAM3": {"board": (245, 410, 317, 474), "white": (251, 418, 275, 466), "black": (287, 418, 311, 466)},
    "CAM4": {"board": (241, 404, 313, 468), "white": (247, 412, 271, 460), "black": (283, 412, 307, 460)},
    "CAM5": {"board": (246, 414, 318, 478), "white": (252, 422, 276, 470), "black": (288, 422, 312, 470)},
}
EXCLUDE_CELLS = ["r5c3"]
_TEX_AMP = 0.012            # fixed matte texture, +-1.2 %
CAM_INDEX = {"CAM1": 0, "CAM2": 1, "CAM3": 2, "CAM4": 3, "CAM5": 4}


def card_rects(cam: str) -> dict:
    b = BOARDS[cam]
    return {"white_rect": list(b["white"]), "black_rect": list(b["black"]), "exclude_cells": list(EXCLUDE_CELLS)}


def fragment(cam: str) -> dict:
    """Config fragment in molddet2 key names (defaults.yaml: grid.exclude_cells, card.mode/white_rect/black_rect)."""
    r = card_rects(cam)
    return {"grid": {"exclude_cells": r["exclude_cells"]},
            "card": {"mode": "card", "white_rect": r["white_rect"], "black_rect": r["black_rect"]}}


def write_fragment(path: str, cam: str) -> None:
    head = (f"# {cam} reference-card rectangles (x0, y0, x1, y1 in pixels), written by synth.card.\n"
            "# Use as an overlay: python -m molddet2.run --config card_rects.yaml ...\n")
    with open(path, "w") as f:
        f.write(head + yaml.safe_dump(fragment(cam), default_flow_style=None, sort_keys=False))


@functools.lru_cache(maxsize=8)
def _assets(cam: str):
    x0, y0, x1, y1 = BOARDS[cam]["board"]
    h, w = y1 - y0, x1 - x0
    rng = np.random.default_rng([909, CAM_INDEX[cam]])
    tex = 1 + _TEX_AMP * 2 * (fbm(rng, h, w, octaves=3, base=6) - 0.5)
    blotch = fbm(rng, h, w, octaves=4, base=5)
    return tex.astype(np.float32), blotch.astype(np.float32)


def fault_state(spec: dict, t: int) -> tuple[str, float]:
    """(state, severity 0..1) of the card at frame t; state in ok / dirty / shadow / removed."""
    for f in spec.get("faults", []):
        k = f["kind"]
        if k == "dirty":
            if t >= f["start"]:
                return "dirty", float(min(1.0, (t - f["start"] + 1) / f["ramp"]))
        elif f["start"] <= t < f["start"] + f["dur"]:
            return k, 1.0 if k == "removed" else float(f.get("depth", 0.45))
    return "ok", 0.0


def card_truth(spec: dict, n_frames: int) -> list[dict]:
    out = []
    for t in range(n_frames):
        st, sev = fault_state(spec, t)
        out.append({"frame": t, "state": st, "severity": round(sev, 3)})
    return out


def _smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def paint_card(img, cam: str, t: int, light, spec: dict) -> None:
    """Paint the card into img (float RGB, in place). light: per-channel factor (lighting x WB x exposure)."""
    state, sev = fault_state(spec, t)
    if state == "removed":
        return
    b = BOARDS[cam]
    bx0, by0, bx1, by1 = b["board"]
    tex, blotch = _assets(cam)
    layer = np.empty((by1 - by0, bx1 - bx0, 3), np.float32)
    layer[:] = BORDER_ALBEDO
    wx0, wy0, wx1, wy1 = (v - o for v, o in zip(b["white"], (bx0, by0, bx0, by0)))
    kx0, ky0, kx1, ky1 = (v - o for v, o in zip(b["black"], (bx0, by0, bx0, by0)))
    white = np.full((wy1 - wy0, wx1 - wx0, 3), WHITE_ALBEDO, np.float32)
    if state == "dirty":
        white *= np.array([1.0, 1 - 0.02 * sev, 1 - 0.10 * sev], np.float32)
        m = (_smooth((blotch[wy0:wy1, wx0:wx1] - 0.50) / 0.2) * 0.45 * sev)[..., None]
        white = white * (1 - m) + np.array([0.30, 0.22, 0.12], np.float32) * m
    elif state == "shadow":
        xs = np.arange(wx0, wx1, dtype=np.float32)[None, :, None]
        edge = (wx0 + wx1) / 2
        white = white * (1 - sev * _smooth((edge - xs) / 5.0 + 0.5))
    layer[wy0:wy1, wx0:wx1] = white
    layer[ky0:ky1, kx0:kx1] = BLACK_ALBEDO
    layer *= tex[..., None]
    img[by0:by1, bx0:bx1] = np.clip(layer * np.asarray(light, np.float32), 0, 1.5)


def make_overlay(spec: dict, cam: str, t: int, exposure):
    """Callable for effects.apply_globals(overlay=...): lighting gain/colour x (white balance x exposure)."""
    exposure = np.asarray(exposure, np.float32)

    def overlay(img, light):
        paint_card(img, cam, t, np.asarray(light, np.float32) * exposure, spec)
    return overlay
