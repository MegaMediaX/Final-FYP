"""Real-photo check of the v2 green rule on the HF Trichoderma phone photos (design v2 section 8, review item on HF).

Runs the per-pixel green rule (Rule B) -> F_G per 16 px sub-cell -> active sub-cells -> connected region area >= A_min
on every keep=True representative of labels-clean.csv whose colour_class is green or none. Rows with final_label
'excluded' and colour_class dark_ambiguous (or black) are left out. Reports firing rates per class with exact
(Clopper-Pearson) 95 % confidence intervals into 04-tests-and-results/hf-check-v2.md.

LABELS ARE AI-MADE (an AI model, then rechecked by AI passes, not by a mycologist); a rate here is agreement with those
labels, not with the truth. Single photos have no card and no time series, so only the green rule can be applied: the
casing-newness test and the state machine are not exercised. Area uses the default (guessed) ground scale.
Nothing is tuned here: the defaults of molddet2/defaults.yaml are used, the range ends are a sensitivity table only.

Usage: python hf_check.py [--labels CSV] [--images DIR] [--out MD]
"""
from __future__ import annotations

import argparse
import csv
import math
import pathlib
import sys

import cv2
import numpy as np
from PIL import Image, ImageOps

from molddet2 import pixels as px
from molddet2.config import Config, load_config
from molddet2.geometry import build_geometry
from molddet2.regions import components, dilate1

ROOT = pathlib.Path(__file__).resolve().parent.parent
LABELS = ROOT / "04-tests-and-results" / "hf-labels" / "labels-clean.csv"
IMAGES = ROOT / "01-sample-data" / "downloads" / "hf-trichoderma"
OUT = ROOT / "04-tests-and-results" / "hf-check-v2.md"
SIZE = (640, 480)
CLASSES = ("green", "none")
ALPHA = 0.05            # two-sided 95 % interval


def _binom_cdf(k: int, n: int, p: float) -> float:
    """P(X <= k) for X ~ Binomial(n, p), summed in log space."""
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 1.0 if k >= n else 0.0
    return sum(math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
                        + i * math.log(p) + (n - i) * math.log1p(-p)) for i in range(0, k + 1))


def _bisect(f, lo: float = 0.0, hi: float = 1.0) -> float:
    """Root of an increasing-sign-change function f on [lo, hi] (f(lo) > 0 > f(hi))."""
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if f(mid) > 0 else (lo, mid)
    return 0.5 * (lo + hi)


def clopper_pearson(k: int, n: int, alpha: float = ALPHA) -> tuple[float, float]:
    """Exact two-sided binomial interval: lower solves P(X>=k)=alpha/2, upper solves P(X<=k)=alpha/2."""
    if n <= 0:
        return (0.0, 1.0)
    lower = 0.0 if k == 0 else _bisect(lambda p: alpha / 2 - (1.0 - _binom_cdf(k - 1, n, p)))
    upper = 1.0 if k == n else _bisect(lambda p: _binom_cdf(k, n, p) - alpha / 2)
    return (lower, upper)


def load_photo(path: pathlib.Path) -> np.ndarray:
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    im.draft("RGB", (SIZE[0] * 2, SIZE[1] * 2))
    return cv2.resize(np.asarray(im), SIZE, interpolation=cv2.INTER_AREA)


def green_fraction_map(rgb: np.ndarray, cfg: Config) -> tuple[np.ndarray, np.ndarray]:
    """(F_G per sub-cell, valid) with the same single-photo normalisation as the detector's no-card path."""
    stats = px.subcell_stats(rgb, cfg, tuple(cfg["grid.roi"]))
    m = np.maximum(stats.lin * px.grayworld_gains(stats.lin, stats.good), cfg["pixel.card_unit_floor"])
    mask = px.green_pixel_mask(m, cfg)
    return px.green_fraction(mask, stats.good, cfg["grid.subcell_px"]), stats.valid


def fires(fg: np.ndarray, valid: np.ndarray, cfg: Config, area_map) -> tuple[bool, bool, float]:
    """(region fires, any sub-cell active, largest region area in mm2) with the detector's region rule (design 5.1,
    regions.build_green_regions): a region is a 4-connected set of active sub-cells (F_G >= f_G); its area is
    the sum over its one-sub-cell dilation of F_G x a(s), so a sub-cell at the activation level counts F_G of its
    ground area, not all of it. `area_map` is the per-sub-cell ground area (array) or one scalar."""
    active = (fg >= cfg["green.f_G"]) & valid
    if not active.any():
        return False, False, 0.0
    a = np.broadcast_to(np.asarray(area_map, dtype=np.float64), fg.shape)
    labels, n = components(active)
    cover = fg * valid
    largest = max(float((cover * a * dilate1(labels == i)).sum()) for i in range(1, n + 1))
    return largest >= cfg["region.A_min"], True, largest


def select(rows: list[dict]) -> list[dict]:
    keep = [r for r in rows if r["keep"] == "True" and r["final_label"] != "excluded"
            and r["colour_class"] in CLASSES]
    return keep


def evaluate(rows: list[dict], images: pathlib.Path, cfg: Config) -> list[dict]:
    area_map = build_geometry(cfg).area
    out = []
    for r in rows:
        fg, valid = green_fraction_map(load_photo(images / r["file"]), cfg)
        region, any_sub, largest = fires(fg, valid, cfg, area_map)
        out.append({**r, "region": region, "any": any_sub, "largest_mm2": largest, "fg_max": float(fg.max())})
    return out


def rate_row(label: str, results: list[dict], key: str) -> str:
    n = len(results)
    k = sum(bool(r[key]) for r in results)
    lo, hi = clopper_pearson(k, n)
    return f"| {label} | {n} | {k} | {k / n:.2f} | {lo:.2f} - {hi:.2f} |" if n else f"| {label} | 0 | 0 | n/a | n/a |"


def table(results: list[dict], key: str) -> list[str]:
    lines = ["| class (final label) | n | fired | rate | exact 95 % CI |", "|---|---|---|---|---|"]
    for cls, name in (("green", "green mold"), ("none", "no mold")):
        lines.append(rate_row(f"{cls} ({name})", [r for r in results if r["colour_class"] == cls], key))
    return lines


def sensitivity(rows: list[dict], images: pathlib.Path, cfg: Config) -> list[str]:
    lines = ["| s_min | f_G | green: fired / n | none: fired / n |", "|---|---|---|---|"]
    for s_min, f_g in ((cfg["green.s_min"], cfg["green.f_G"]), (0.08, 0.15), (0.15, 0.15), (0.10, 0.10), (0.10, 0.30)):
        res = evaluate(rows, images, cfg.with_values({"green.s_min": s_min, "green.f_G": f_g}))
        cells = []
        for cls in CLASSES:
            sel = [r for r in res if r["colour_class"] == cls]
            cells.append(f"{sum(r['region'] for r in sel)} / {len(sel)}")
        mark = " (default)" if (s_min, f_g) == (cfg["green.s_min"], cfg["green.f_G"]) else ""
        lines.append(f"| {s_min}{mark} | {f_g} | {cells[0]} | {cells[1]} |")
    return lines


def reading(res: list[dict]) -> list[str]:
    """Plain-language findings computed from the numbers, so the text cannot drift from the table."""
    g = [r for r in res if r["colour_class"] == "green"]
    z = [r for r in res if r["colour_class"] == "none"]
    kg, kz = sum(r["region"] for r in g), sum(r["region"] for r in z)
    lines = [f"- Green photos: {kg} of {len(g)} fired; no-mold photos: {kz} of {len(z)} fired."]
    if z and kz / len(z) > 0.25:
        lines.append("- **The green rule alone is not specific on these photos**: it fires on a large share of the no-mold "
                     "ones, so a single-photo green test cannot separate mold from no mold here. v2 does not "
                     "alarm on colour alone: it also needs the casing-newness test (a sub-cell that was already green at "
                     "casing never counts), which single photos cannot supply; growth is not required for green. Possible causes (not checked here): green-tinted light or backgrounds, "
                     "wet substrate, grey-blue condensation. No threshold was changed because of this.")
    elif g and kg == len(g):
        lines.append("- The rule fires on every green photo and rarely on the no-mold ones.")
    lines.append("- No-mold photos that fired (file: label note):")
    lines += [f"  - {r['file']}: {r.get('note', '')[:90]}" for r in z if r["region"]] or ["  - none"]
    lines.append("- Green photos that did not fire: " + (", ".join(r["file"] for r in g if not r["region"]) or "none") + ".")
    lines += [
        "- Few independent photos, so the intervals are wide; no claim beyond the rates above is supported.",
        "- Not tested: timing, growth, lighting changes, false-alarm rate on a real bed over weeks (needs the live camera).",
    ]
    return lines


def report(rows_all: list[dict], images: pathlib.Path, cfg: Config) -> str:
    reps = select(rows_all)
    res = evaluate(reps, images, cfg)
    dup_pool = [r for r in rows_all if r["final_label"] != "excluded" and r["colour_class"] in CLASSES]
    dup_res = evaluate(dup_pool, images, cfg)
    sub_area = float(build_geometry(cfg).area.mean())
    a_min = cfg["region.A_min"]
    parts = [
        "# HF Trichoderma photos: v2 green rule check",
        "",
        "**The labels are AI-made.** They come from an AI labelling pass, then AI rechecks and spot checks "
        "(`hf-labels/labels-clean-summary.md`). No human expert verified them. Rates below measure agreement with "
        "those labels, not with the truth, and a disagreement can be a label error.",
        "",
        "## What was run",
        "",
        f"- Green rule of design v2 (per-pixel Rule B, s_min {cfg['green.s_min']}, hue {cfg['green.hue_lo']}-"
        f"{cfg['green.hue_hi']} deg, V {cfg['green.v_lo']}-{cfg['green.v_hi']}); a sub-cell (16 px) is active at "
        f"F_G >= {cfg['green.f_G']}.",
        f"- An image fires when a 4-connected set of active sub-cells has area >= A_min ({a_min:.0f} mm2). Area is the "
        f"detector's rule: sum over the region dilated by one sub-cell of F_G x a(s), a(s) = {sub_area:.0f} mm2 from the "
        f"default ground width ({cfg['geometry.bed_width_mm']:.0f} mm), which is a guess. The photos have no known "
        f"scale, so this is only a size filter of about {math.ceil(a_min / sub_area)} fully green sub-cells.",
        "- Single photos: no reference card (gray-world normalisation, as in the detector's no-card path), no casing "
        "reference, no time series. The newness test and state machine are not exercised here (growth is not part of the green rule).",
        "- Defaults only; nothing was tuned on these photos. The sensitivity table is for information.",
        "- Selection: `keep=True` representatives of `labels-clean.csv` (one per duplicate group), colour_class green or "
        "none. Excluded rows, dark_ambiguous and black rows are left out.",
        "",
        "## Firing rate per class (independent representatives)",
        "",
        *table(res, "region"),
        "",
        "Any single active sub-cell (no size filter):",
        "",
        *table(res, "any"),
        "",
        "## Same rule on every labelled photo (duplicates included)",
        "",
        "Many photos are near-duplicates of each other (dup groups), so these counts are NOT independent and the "
        "intervals are too narrow. Shown only to see whether the representatives are typical.",
        "",
        *table(dup_res, "region"),
        "",
        "## Sensitivity (fired / n among the representatives)",
        "",
        *sensitivity(reps, images, cfg),
        "",
        "## Reading the result",
        "",
        *reading(res),
        "",
    ]
    return "\n".join(parts)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--labels", default=str(LABELS))
    ap.add_argument("--images", default=str(IMAGES))
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)
    with open(args.labels, newline="") as fh:
        rows = list(csv.DictReader(fh))
    text = report(rows, pathlib.Path(args.images), load_config())
    pathlib.Path(args.out).write_text(text)
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
