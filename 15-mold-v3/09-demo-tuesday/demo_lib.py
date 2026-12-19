"""Shared demo logic. The detector is the frozen 07 code, imported, never edited.
sys.dont_write_bytecode stops the import from writing __pycache__ into 07 / 02-code."""
import pathlib
import sys

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
V3 = HERE.parent
sys.path.insert(0, str(V3 / "07-proof-of-concept" / "code"))

import numpy as np
from PIL import Image, ImageOps

import poc_bank as B  # noqa: E402  (sets HF_HUB_OFFLINE=1: weights come from the local cache only)
import poc_lib as P  # noqa: E402

DATA = HERE / "data"
RAW = V3 / "01-data" / "raw"
GRID = 32
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".bmp"}
MIN_PHOTOS, MAX_PHOTOS = 30, 100
HOLDOUT = 0.30


def device():
    import torch
    if not torch.cuda.is_available():
        raise SystemExit("No CUDA GPU visible. The frozen extractor runs in fp16 and needs the laptop GPU.")
    return "cuda"


def list_images(folder):
    """Image files sorted by name. capture.py names start with a timestamp, so this is capture order."""
    return sorted(p for p in pathlib.Path(folder).iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXT)


def split_holdout(paths, frac=HOLDOUT):
    """Fit on the first part, hold out the LAST contiguous part (in capture order) for the threshold.
    A random split would put near-identical neighbouring frames on both sides."""
    n_held = max(1, int(round(len(paths) * frac)))
    if n_held >= len(paths):
        raise ValueError("not enough photos to hold any out")
    return list(paths[:-n_held]), list(paths[-n_held:])


def threshold_from_scores(scores, margin=1.0):
    """07 rule (poc_lib.threshold_for), one photo = one cluster; margin is a demo-only multiplier."""
    t, _ = P.threshold_for([(i, 0, float(s)) for i, s in enumerate(scores)])
    return t * margin


def brightness(path):
    with Image.open(path) as im:
        return float(np.asarray(im.convert("L").resize((64, 64))).mean())


def patch_distances(bank, feat, dev):
    """(GRID, GRID) nearest-neighbour distance per patch; its max equals poc_bank.score_features."""
    import torch
    q = feat.to(dev).float()
    with torch.no_grad():
        d = torch.cat([torch.cdist(q[i:i + 512], bank).min(1).values for i in range(0, len(q), 512)])
    return d.cpu().numpy().reshape(GRID, GRID)


def overlay(path, dist, threshold, max_side=960):
    """Heat overlay on the photo. The colour scale is fixed to the threshold (not per frame), so a
    healthy photo stays clean: nothing below 0.85*t is coloured, full red from 1.3*t."""
    with Image.open(path) as im:
        base = ImageOps.exif_transpose(im).convert("RGB")
    base.thumbnail((max_side, max_side))
    level = np.clip((dist / max(threshold, 1e-9) - 0.85) / 0.45, 0.0, 1.0).astype(np.float32)
    lv = np.asarray(Image.fromarray(level).resize(base.size, Image.BILINEAR))[..., None]
    colour = np.concatenate([np.ones_like(lv), 1.0 - lv, np.zeros_like(lv)], axis=2) * 255  # yellow -> red
    alpha = np.where(lv > 0, 0.25 + 0.4 * lv, 0.0)
    out = np.asarray(base, np.float32) * (1 - alpha) + colour * alpha
    return Image.fromarray(out.astype(np.uint8))


class Persistence:
    """Alarm after `on` consecutive frames above threshold; clears after `off` consecutive frames not above."""

    def __init__(self, on=3, off=3):
        if on < 1 or off < 1:
            raise ValueError("on/off must be >= 1")
        self.on, self.off = on, off
        self.alarm, self.above, self.below = False, 0, 0

    def update(self, is_above):
        self.above = self.above + 1 if is_above else 0
        self.below = 0 if is_above else self.below + 1
        if self.above >= self.on:
            self.alarm = True
        elif self.below >= self.off:
            self.alarm = False
        return self.alarm


class Detector:
    def __init__(self, bank, threshold, ref_brightness, extractor, dev):
        self.bank, self.threshold, self.ref = bank, float(threshold), ref_brightness
        self.ex, self.dev = extractor, dev

    def score(self, path):
        dist = patch_distances(self.bank, self.ex(path), self.dev)
        out = dict(score=float(dist.max()), dist=dist, threshold=self.threshold, light_warning=None)
        if self.ref:
            mean, std = self.ref
            delta = brightness(path) - mean
            if abs(delta) > max(12.0, 3 * std):
                out["light_warning"] = f"brightness differs from the healthy photos by {delta:+.0f} of 255"
        return out


def fit_detector(fit_paths, held_paths, extractor, dev, seed=0, margin=1.0):
    """Bank from fit photos, threshold from held-out healthy photos. Returns (bank, threshold, scores)."""
    bank = B.build_bank([extractor(p) for p in fit_paths], seed, dev)
    scores = [B.score_features(bank, extractor(p), dev) for p in held_paths]
    return bank, threshold_from_scores(scores, margin), scores
