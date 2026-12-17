"""Tiny deterministic frame factory for molddet2 tests (no dependency on the synth package)."""
from __future__ import annotations

import datetime as dt
import pathlib

import numpy as np
from PIL import Image

BED = np.array([112.0, 84.0, 58.0])     # brown casing-soil colour
GREEN = np.array([60.0, 140.0, 55.0])
WHITE = np.array([226.0, 222.0, 214.0])    # near-neutral white mycelium
T0 = dt.datetime(2026, 1, 1, 0, 0, 0)


def disc(cx: int, cy: int, r: float, shape=(480, 640)) -> np.ndarray:
    yy, xx = np.mgrid[:shape[0], :shape[1]]
    return (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r


CARD_CFG = {"card": {"mode": "card", "white_rect": [10, 10, 50, 50], "black_rect": [60, 10, 100, 50]},
            "grid": {"mask_rects": [[0, 0, 112, 64]]}}


def frame(seed: int, patches=(), gain: float = 1.0, noise: float = 1.0, card=None) -> np.ndarray:
    """patches: iterable of (mask, colour, alpha). card: None or (white_level, black_level) 0-255 drawn in the rects."""
    rng = np.random.default_rng(abs(seed))
    img = np.zeros((480, 640, 3)) + BED
    for mask, colour, alpha in patches:
        img[mask] = (1 - alpha) * img[mask] + alpha * np.asarray(colour)
    img = img * gain
    if card is not None:       # card = (white, black), each a level or an RGB triple (0-255)
        img[10:50, 10:50] = np.asarray(card[0], float) * gain
        img[10:50, 60:100] = np.asarray(card[1], float)
    img = img + rng.normal(0, noise, img.shape)
    return np.clip(img, 0, 255).astype(np.uint8)


def write_frames(directory, n: int, patch_fn=None, gain_fn=None, step_h: float = 1.0, start: int = 0,
                 card=None) -> list[str]:
    """Write CAM1_YYYYMMDD_HHMMSS.jpg frames; patch_fn(i) -> patches, gain_fn(i) -> gain."""
    d = pathlib.Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    names = []
    for i in range(start, start + n):
        t = T0 + dt.timedelta(hours=step_h * i)
        arr = frame(i, patch_fn(i) if patch_fn else (), gain_fn(i) if gain_fn else 1.0,
                    card=card(i) if callable(card) else card)
        name = f"CAM1_{t:%Y%m%d_%H%M%S}.jpg"
        Image.fromarray(arr).save(d / name, quality=95)
        names.append(name)
    return names


def write_events(directory, rows: list[tuple[str, str]]) -> None:
    lines = ["timestamp,camera,event,note"] + [f"{ts},CAM1,{ev}," for ts, ev in rows]
    (pathlib.Path(directory) / "events.csv").write_text("\n".join(lines) + "\n")


def run_frames(tmp_path, n: int, cfg, patch_fn=None, events=(), card=None, gain_fn=None, name: str = "frames"):
    """Write n hourly frames (+ events) under tmp_path/name and run the pipeline; returns (frames dir, PipelineRun)."""
    from molddet2.pipeline import run_pipeline
    fr = tmp_path / name
    write_frames(fr, n, patch_fn, gain_fn, card=card)
    if events:
        write_events(fr, list(events))
    return fr, run_pipeline(cfg, fr, tmp_path / (name + "_out"), write_images=False)
