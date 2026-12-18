"""Single-photo mold check: NORMAL / SUSPECT / CANNOT_JUDGE, never an alarm.

Reuses molddet2 pixel code (grey-world white balance, per-pixel green rule, validity gates). Additive: nothing in the
time-series detector is changed. Thresholds live in photocheck.yaml (all guesses for the real chamber camera).

CLI: python -m molddet2.photocheck PHOTO [PHOTO ...] [--out DIR] [--config YAML] [--json]
"""
from __future__ import annotations

import argparse
import copy
import json
import pathlib
import sys
from dataclasses import dataclass, field
from typing import Any, Mapping

import cv2
import numpy as np
import yaml
from PIL import Image, ImageOps

from . import pixels as px
from .config import Config, load_config

NORMAL, SUSPECT, CANNOT_JUDGE = "NORMAL", "SUSPECT", "CANNOT_JUDGE"
STATUSES = (NORMAL, SUSPECT, CANNOT_JUDGE)
PHOTO_DEFAULTS_PATH = pathlib.Path(__file__).with_name("photocheck.yaml")
KIND_COLOURS = {"green": (0, 230, 0), "teal": (0, 220, 220), "brown": (255, 140, 0), "black": (255, 0, 255)}
SUB = 16


class PhotoConfigError(ValueError):
    """Invalid photo-check configuration."""


def _merge(base: Mapping, over: Mapping) -> dict:
    out = copy.deepcopy(dict(base))
    for key, val in over.items():
        if key not in base:
            raise PhotoConfigError(f"unknown photocheck key: {key}")
        if isinstance(base[key], Mapping):
            if not isinstance(val, Mapping):
                raise PhotoConfigError(f"{key}: expected a mapping")
            out[key] = _merge(base[key], val)
        elif isinstance(base[key], str) != isinstance(val, str) or isinstance(val, bool) != isinstance(base[key], bool):
            raise PhotoConfigError(f"{key}: wrong type {val!r}")
        else:
            out[key] = val
    return out


def load_photo_config(path: str | pathlib.Path | None = None, overrides: Mapping | None = None) -> dict:
    """Packaged defaults, overlaid by an optional YAML file and optional nested overrides; validated."""
    cfg = yaml.safe_load(PHOTO_DEFAULTS_PATH.read_text())
    for src in (None if path is None else _read_overlay(pathlib.Path(path)), overrides):
        if src:
            cfg = _merge(cfg, src)
    d = cfg["decision"]
    if not 0 < d["normal_frac"] < d["suspect_frac"] <= 1:
        raise PhotoConfigError("decision: need 0 < normal_frac < suspect_frac <= 1")
    if cfg["dark"]["policy"] not in ("suspect", "watch"):
        raise PhotoConfigError("dark.policy must be 'suspect' or 'watch'")
    return cfg


def _read_overlay(p: pathlib.Path) -> Mapping:
    if not p.is_file():
        raise PhotoConfigError(f"config file not found: {p}")
    try:
        data = yaml.safe_load(p.read_text())
    except yaml.YAMLError as exc:
        raise PhotoConfigError(f"cannot parse {p}: {exc}") from exc
    if not isinstance(data, Mapping):
        raise PhotoConfigError(f"{p}: top level must be a mapping")
    return data


@dataclass(frozen=True)
class Region:
    kind: str                         # green | teal | brown | black
    area_frac: float                  # share of the valid image
    bbox: tuple[int, int, int, int]   # x0, y0, x1, y1 in the 640x480 working frame
    contour: np.ndarray = field(repr=False, compare=False, default=None)

    def to_dict(self) -> dict:
        return {"kind": self.kind, "area_frac": round(self.area_frac, 5), "bbox": list(self.bbox)}


@dataclass(frozen=True)
class PhotoResult:
    status: str
    reasons: list[str]
    regions: list[Region]
    watch: list[str]
    metrics: dict[str, float]
    white_mask: np.ndarray | None = field(repr=False, compare=False, default=None)

    def to_dict(self) -> dict:
        return {"status": self.status, "reasons": self.reasons, "regions": [r.to_dict() for r in self.regions],
                "watch": self.watch, "metrics": {k: round(float(v), 5) for k, v in self.metrics.items()}}


def _cannot(reasons: list[str], metrics: dict, watch: list[str] | None = None) -> PhotoResult:
    return PhotoResult(CANNOT_JUDGE, reasons, [], watch or [], metrics)


def _clean(mask: np.ndarray, e: Mapping) -> np.ndarray:
    m = mask.astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((e["open_px"],) * 2, np.uint8))
    return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((e["close_px"],) * 2, np.uint8)).astype(bool)


def _regions(mask: np.ndarray, kind_of, min_px: float, valid_px: float) -> list[Region]:
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    out = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area < min_px:
            continue
        sel = (lab == i).astype(np.uint8)
        cnts, _ = cv2.findContours(sel, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        out.append(Region(kind_of(lab == i), float(area) / valid_px, (int(x), int(y), int(x + w), int(y + h)),
                          max(cnts, key=cv2.contourArea)))
    return sorted(out, key=lambda r: -r.area_frac)


def _quality(rgb: np.ndarray, cfg: Mapping, base: Config) -> tuple[list[str], dict, px.SubStats]:
    g, size = cfg["gates"], cfg["size"]
    stats = px.subcell_stats(rgb, base, (0, 0, size[0], size[1]))
    grey = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    gains = px.grayworld_gains(stats.lin, stats.good)
    m = {"median_luma": float(np.median(grey)) / 255.0,
         "clip_frac": float((rgb >= base["pixel.clip_level"]).any(axis=2).mean()),
         "blur_lapvar": float(cv2.Laplacian(grey, cv2.CV_64F).var()),
         "cast_ratio": float(gains.max() / gains.min()),
         "valid_frac": float(stats.valid.mean())}
    bad = [name for name, hit in (("too_dark", m["median_luma"] < g["dark_luma"]),
                                  ("overexposed", m["clip_frac"] > g["clip_frac"]),
                                  ("blurry", m["blur_lapvar"] < g["blur_lapvar"]),
                                  ("colour_cast", m["cast_ratio"] > g["cast_ratio"]),
                                  ("too_few_valid", m["valid_frac"] < g["min_valid_frac"])) if hit]
    return bad, m, stats


def _white_watch(rgb: np.ndarray, gains: np.ndarray, valid_px: float, cfg: Mapping, base: Config,
                 stats: px.SubStats) -> tuple[list[str], np.ndarray]:
    w = cfg["white"]
    _, s, v = px.hue_sat_val(px.reencode(stats.mu * gains, base["pixel.gamma"]))     # per sub-cell mean colour
    grey = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    tex = np.abs(cv2.Laplacian(grey.astype(np.float32), cv2.CV_32F))
    cell_tex = px.blocks(tex, SUB).mean(axis=(1, 3))
    cells = (v >= w["v_min"]) & (s <= w["s_max"]) & (cell_tex >= w["texture_min"]) & stats.valid
    mask = np.kron(cells.astype(np.uint8), np.ones((SUB, SUB), np.uint8)).astype(bool)
    frac = float(mask.sum()) / valid_px
    return ([f"white anomaly (pale fuzzy area {frac:.1%}), watch only"] if frac >= w["watch_frac"] else []), mask


def check_photo(rgb: np.ndarray, cfg: Mapping | None = None) -> PhotoResult:
    """rgb: uint8 (480, 640, 3) working frame. Returns NORMAL, SUSPECT or CANNOT_JUDGE with the evidence."""
    cfg = cfg or load_photo_config()
    base = load_config()
    e, d, dec = cfg["evidence"], cfg["dark"], cfg["decision"]
    bad, metrics, stats = _quality(rgb, cfg, base)
    if bad:
        return _cannot(bad, metrics)
    valid_px = float(np.kron(stats.valid.astype(np.uint8), np.ones((SUB, SUB), np.uint8)).sum())
    cap = e["gain_cap"]
    gains = np.clip(px.grayworld_gains(stats.lin, stats.good), 1.0 / cap, cap)
    mm = np.maximum(stats.lin * gains, base["pixel.card_unit_floor"])
    p = px.reencode(mm, base["pixel.gamma"])
    h, s, v = px.hue_sat_val(p)
    vmask = np.kron(stats.valid.astype(np.uint8), np.ones((SUB, SUB), np.uint8)).astype(bool)
    cfg_g = base.with_values({"green.s_min": e["s_min"]})
    green = px.green_pixel_mask(mm, cfg_g) & (s <= e["s_max"]) & stats.good & vmask
    green = _clean(green, e)
    metrics["green_frac"] = float(green.sum()) / valid_px
    raw = px.green_pixel_mask(np.maximum(stats.lin, base["pixel.card_unit_floor"]), cfg_g) & stats.good & vmask
    metrics["raw_green_frac"] = float(raw.sum()) / valid_px      # before white balance, which would hide a green cast
    if max(metrics["green_frac"], metrics["raw_green_frac"]) > cfg["gates"]["green_dominated"]:
        return _cannot(["green_dominated"], metrics)
    min_px = e["min_region_frac"] * valid_px
    regs = _regions(green, lambda sel: "teal" if np.median(h[sel]) >= e["teal_hue_from"] else "green", min_px, valid_px)
    watch, white_mask = _white_watch(rgb, gains, valid_px, cfg, base, stats)
    luma = (mm * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(axis=2)
    bg = cv2.blur(luma, (d["window"], d["window"]))
    clipped = (rgb >= base["pixel.clip_level"]).any(axis=2)
    dark = _clean((luma < d["rel"] * bg) & ~clipped & vmask & ~green, e)
    def dark_kind(sel):
        ms, mv, mh = np.median(s[sel]), np.median(v[sel]), np.median(h[sel])
        if ms < d["brown_s_min"]:
            return "black" if mv <= d["black_v_max"] else "grey"
        return "brown" if d["brown_hue_lo"] <= mh <= d["brown_hue_hi"] else "other"

    dregs = [r for r in _regions(dark, dark_kind, d["min_area_frac"] * valid_px, valid_px) if r.kind in ("black", "brown")]
    if d["policy"] == "suspect":
        regs = sorted(regs + dregs, key=lambda r: -r.area_frac)
    else:
        watch += [f"dark {r.kind} patch {r.area_frac:.1%}, watch only" for r in dregs]
    total = sum(r.area_frac for r in regs)
    metrics["flagged_frac"] = total
    if total >= dec["suspect_frac"] and regs:
        return PhotoResult(SUSPECT, [], regs, watch, metrics, white_mask)
    if total >= dec["normal_frac"]:
        return PhotoResult(CANNOT_JUDGE, ["borderline_evidence"], regs, watch, metrics, white_mask)
    return PhotoResult(NORMAL, [], [], watch, metrics, white_mask)


def load_photo(path: str | pathlib.Path, size=(640, 480)) -> np.ndarray:
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    im.draft("RGB", (size[0] * 2, size[1] * 2))
    return cv2.resize(np.asarray(im), tuple(size), interpolation=cv2.INTER_AREA)


def check_file(path: str | pathlib.Path, cfg: Mapping | None = None) -> PhotoResult:
    cfg = cfg or load_photo_config()
    try:
        rgb = load_photo(path, cfg["size"])
    except (OSError, ValueError, SyntaxError):
        return _cannot(["unreadable"], {})
    return check_photo(rgb, cfg)


BANNER = {NORMAL: (30, 120, 30), SUSPECT: (200, 120, 0), CANNOT_JUDGE: (90, 90, 90)}


def annotate(rgb: np.ndarray, res: PhotoResult) -> np.ndarray:
    """Photo with suspect regions outlined and a status banner below (the banner never says 'alarm')."""
    img = rgb.copy()
    for r in res.regions:
        col = KIND_COLOURS[r.kind]
        cv2.drawContours(img, [r.contour], -1, col, 2)
        x0, y0 = r.bbox[0], max(r.bbox[1] - 4, 12)
        cv2.putText(img, f"{r.kind} {r.area_frac:.1%}", (x0, y0), cv2.FONT_HERSHEY_SIMPLEX, 0.5, col, 1, cv2.LINE_AA)
    if res.white_mask is not None and res.watch and any("white" in w for w in res.watch):
        cnts, _ = cv2.findContours(res.white_mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(img, cnts, -1, (255, 255, 255), 1)
    bar = np.zeros((44, img.shape[1], 3), np.uint8)
    bar[:] = BANNER[res.status]
    note = ", ".join(res.reasons) if res.reasons else ("check this spot by eye" if res.status == SUSPECT else "")
    if res.watch:
        note = (note + "; " if note else "") + res.watch[0]
    cv2.putText(bar, f"PHOTO CHECK: {res.status}", (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(bar, note[:90], (8, 38), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
    return np.vstack([img, bar])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="molddet2.photocheck", description="Single-photo mold check (never an alarm).")
    ap.add_argument("photos", nargs="+")
    ap.add_argument("--out", help="folder for annotated JPEGs and photocheck.json")
    ap.add_argument("--config", help="YAML overlay of molddet2/photocheck.yaml")
    ap.add_argument("--json", action="store_true", help="print JSON instead of one line per photo")
    args = ap.parse_args(argv)
    try:
        cfg = load_photo_config(args.config)
    except PhotoConfigError as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 2
    out = pathlib.Path(args.out) if args.out else None
    if out:
        out.mkdir(parents=True, exist_ok=True)
    summary = []
    for name in args.photos:
        path = pathlib.Path(name)
        res = check_file(path, cfg)
        summary.append({"file": path.name, **res.to_dict()})
        if not args.json:
            extra = f" ({', '.join(res.reasons)})" if res.reasons else ""
            print(f"{path.name}: {res.status}{extra}")
        if out and "unreadable" not in res.reasons:
            ann = annotate(load_photo(path, cfg["size"]), res)
            Image.fromarray(ann).save(out / f"{path.stem}_photocheck.jpg", quality=85)
    if out:
        (out / "photocheck.json").write_text(json.dumps(summary, indent=1))
    if args.json:
        print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
