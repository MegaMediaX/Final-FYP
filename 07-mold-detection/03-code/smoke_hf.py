"""Smoke test of molddet on the HF Trichoderma phone photos (unlabelled, single time point).

(a) Snapshot check, design 5.3: each image's own bed median is the baseline; green score GS per
    16 px sub-cell; cell flagged if >= green.cell_area_on of its sub-cells have GS >= gs_on.
    Agreement is reported against the colour-profile helper's pixel rule B (cellfrac.npy,
    an unlabelled proxy, NOT ground truth).
(b) Plumbing run: the real CLI pipeline on 10 distinct photos treated as consecutive frames.
Writes 04-tests-and-results/hf-smoke-test.md and hf-smoke/ (resized frames, run outputs, figure).
"""
from __future__ import annotations

import datetime as dt
import pathlib
import sys

import cv2
import matplotlib
import numpy as np
from PIL import Image, ImageOps

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from molddet.cells import aggregate  # noqa: E402
from molddet.config import load_config  # noqa: E402
from molddet.features import subcell_stats  # noqa: E402
from molddet.pipeline import run_pipeline  # noqa: E402
from molddet.reference import bed_median  # noqa: E402
from molddet.scoring import green_score, log_ratio  # noqa: E402
from molddet.cellreport import cell_max  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "01-sample-data" / "downloads" / "hf-trichoderma"
OUT = ROOT / "04-tests-and-results"
CELLFRAC = OUT / "hf-profile-data" / "cellfrac.npy"
SIZE = (640, 480)


def load(path: pathlib.Path) -> np.ndarray:
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    im.draft("RGB", (SIZE[0] * 2, SIZE[1] * 2))
    return cv2.resize(np.asarray(im), SIZE, interpolation=cv2.INTER_AREA)


def snapshot(rgb: np.ndarray, cfg) -> dict:
    s = subcell_stats(rgb, cfg, (0, 0, 640, 480))
    med = np.maximum(bed_median(s.mu, s.valid), 1e-6)
    L = log_ratio(s.mu, np.broadcast_to(med, s.mu.shape), cfg["pixel.eps"])
    gs = green_score(L)
    active = (gs >= cfg["green.gs_on"]) & s.valid
    area, _, known = aggregate(active, s.valid, 5, cfg["cell.min_valid_frac"])
    return {"gs": gs, "valid": s.valid, "active": active, "area": area,
            "flag": np.nan_to_num(area, nan=0) >= cfg["green.cell_area_on"],
            "gs_max": cell_max(gs, s.valid, 5)}


def auc(score: np.ndarray, label: np.ndarray) -> float | None:
    pos, neg = score[label], score[~label]
    if not len(pos) or not len(neg):
        return None
    ranks = np.argsort(np.argsort(np.concatenate([pos, neg]))) + 1
    return float((ranks[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def main() -> int:
    cfg = load_config(None)
    files = sorted(SRC.glob("*.jpg"))
    snaps = [snapshot(load(f), cfg) for f in files]
    flag = np.stack([s["flag"] for s in snaps])
    gs_max = np.nan_to_num(np.stack([s["gs_max"] for s in snaps]), nan=-9)
    n_flag = flag.sum(axis=(1, 2))
    ruleb = np.load(CELLFRAC) >= 0.15
    rb_n = ruleb.sum(axis=(1, 2))
    img_g1, img_g3 = n_flag >= 1, n_flag >= 3
    img_b3 = rb_n >= 3
    both3 = int((img_g3 & img_b3).sum())
    cell_auc = auc(gs_max.ravel(), ruleb.ravel())
    gs_flag = np.concatenate([s["gs"][s["valid"]] for s in snaps])
    # plumbing run
    pick = files[:: max(len(files) // 10, 1)][:10]
    frames = OUT / "hf-smoke" / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    t0 = dt.datetime(2026, 12, 18)
    for i, f in enumerate(pick):
        Image.fromarray(load(f)).save(frames / f"CAM1_{t0 + dt.timedelta(hours=i):%Y%m%d_%H%M%S}.jpg", quality=12)
    run = run_pipeline(cfg, frames, OUT / "hf-smoke" / "run", write_images=True)
    statuses = [r.status for r in run.results["CAM1"]]
    # figure: 6 images with the most flagged cells
    top = np.argsort(-n_flag)[:6]
    fig, axes = plt.subplots(2, 6, figsize=(20, 6))
    for k, i in enumerate(top):
        rgb = load(files[i])
        axes[0, k].imshow(rgb)
        axes[0, k].set_title(f"{files[i].name[:18]}\nflagged cells {n_flag[i]}", fontsize=8)
        ov = np.kron(np.nan_to_num(snaps[i]["gs"], nan=0), np.ones((16, 16)))
        axes[1, k].imshow(ov, vmin=-0.5, vmax=0.6, cmap="RdYlGn")
        axes[1, k].set_title("GS (green score)", fontsize=8)
        for a in axes[:, k]:
            a.axis("off")
    fig.tight_layout()
    fig.savefig(OUT / "hf-smoke-overlay.png", dpi=80)
    lines = [
        "# HF Trichoderma smoke test of molddet", "",
        f"Data: {len(files)} phone photos in `01-sample-data/downloads/hf-trichoderma` (read only, no labels, no healthy class, single time point). "
        "Script: `03-code/smoke_hf.py`. Config: design defaults (the colour-profile helper's thresholds are for a different, pixel-gated absolute rule; "
        "its hint to normalise by a within-image reference is what the bed-median baseline below does).", "",
        "## (a) Within-image snapshot check of the green score (design 5.3)", "",
        "Method: resize to 640x480, per-image bed median = baseline, GS per 16 px sub-cell, sub-cell active at GS >= green.gs_on (0.20), "
        "cell flagged when >= 8 % of its sub-cells are active. No persistence or growth (single frame).", "",
        f"- images with >= 1 flagged cell: {int(img_g1.sum())}/{len(files)} ({img_g1.mean():.0%}); with >= 3 flagged cells: {int(img_g3.sum())} ({img_g3.mean():.0%})",
        f"- helper's pixel rule B (>= 15 % mold-coloured pixels in a cell): images with >= 3 flagged cells: {int(img_b3.sum())}",
        f"- images flagged (>= 3 cells) by both: {both3}; by GS only: {int((img_g3 & ~img_b3).sum())}; by rule B only: {int((~img_g3 & img_b3).sum())}",
        f"- cell-level AUC of GS (max over the cell's sub-cells) against rule-B cell flags (a proxy label, not ground truth): "
        f"{'n/a' if cell_auc is None else f'{cell_auc:.2f}'}",
        f"- GS over all valid sub-cells: median {np.median(gs_flag):.3f}, 95th pct {np.percentile(gs_flag, 95):.3f}, 99th pct {np.percentile(gs_flag, 99):.3f}",
        "", "Overlay of the six most-flagged images: `hf-smoke-overlay.png`.", "",
        "## (b) Plumbing run of the CLI pipeline", "",
        f"10 distinct photos (every ~{max(len(files) // 10, 1)}th file) resized to 640x480 JPEG q12 and treated as hourly frames of one camera, run through `run_pipeline`. "
        "They are different bags, so this is not a time series and says nothing about detection; it only shows the code runs on real phone JPEGs.",
        "", f"- frame statuses: {statuses}", f"- final system status: {run.results['CAM1'][-1].system_status}",
        "- outputs: `hf-smoke/run/` (logs, annotated JPEGs, status.json)", "",
        "## What this does and does not show", "",
        "- Shows the green score is computable on real compressed photos and is dominated by a small tail of sub-cells; how often it fires and how it overlaps the helper's rule is above.",
        "- Does not show accuracy: no labels, no healthy bags, phone AWB/HDR, bag-plastic glare, a different substrate (straw/sawdust, not casing), a different camera. "
        "Using the image's own median as baseline is optimistic (it removes global colour cast by construction), and mold covering most of the frame would be normalised away.",
        "- Nothing here tests growth rate, persistence, the white rule or false alarms on a healthy bed.", "",
    ]
    (OUT / "hf-smoke-test.md").write_text("\n".join(lines))
    print("\n".join(lines[8:16]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
