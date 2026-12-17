"""Annotated JPEG (design 7.3): frame, cell grid, region outlines with area and rate, text bar."""
from __future__ import annotations

import os
import pathlib
import tempfile

import cv2
import numpy as np
from PIL import Image

from .config import Config
from .geometry import Geometry
from .ingest import iso_utc
from .results import FrameResult

BAR_PX = 40
COLOURS = {"GREEN_MOLD": (230, 0, 0), "GREEN_AFTER_WHITE": (230, 0, 0), "WHITE_ANOMALY": (255, 0, 255),
           "PROBABLE_MUSHROOM": (0, 220, 220), "WATCH": (255, 220, 0)}


def _outline(img: np.ndarray, mask: np.ndarray, geo: Geometry, colour, width: int = 2) -> tuple[int, int]:
    big = np.kron(mask.astype(np.uint8), np.ones((geo.sub, geo.sub), np.uint8))
    cnts, _ = cv2.findContours(big, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    ox, oy = geo.roi[0], geo.roi[1]
    for c in cnts:
        cv2.polylines(img, [c + np.array([[[ox, oy]]])], True, colour, width)
    ys, xs = np.nonzero(mask)
    return ox + int(xs.min()) * geo.sub, oy + int(ys.min()) * geo.sub


def _tag(reg) -> str:
    sym = "G" if reg.rule == "green" else "W"
    rate = "n/a" if not np.isfinite(reg.g24) else f"{reg.g24:+.0f}/d"
    return f"{sym} {reg.area:,.0f} mm2 {rate}"


def annotate(rgb: np.ndarray, res: FrameResult, geo: Geometry, cfg: Config) -> Image.Image:
    h, w = rgb.shape[:2]
    img = rgb.copy()
    nr, nc = geo.cell_shape
    span = geo.k * geo.sub
    for r in range(nr):
        for c in range(nc):
            x0, y0 = geo.roi[0] + c * span, geo.roi[1] + r * span
            if geo.excluded[r, c]:
                cv2.rectangle(img, (x0, y0), (x0 + span, y0 + span), (60, 60, 60), -1)
            cv2.rectangle(img, (x0, y0), (x0 + span, y0 + span), (50, 50, 50), 1)
    for reg in res.regions:
        colour = COLOURS.get(reg.label)
        if colour is None:
            continue
        x, y = _outline(img, reg.mask, geo, colour)
        cv2.putText(img, _tag(reg), (x + 2, max(y + 12, 12)), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
    canvas = np.zeros((h + BAR_PX, w, 3), np.uint8)
    canvas[:h] = img
    day = "-" if res.days_since_casing is None else f"{res.days_since_casing:.1f}"
    cv2.putText(canvas, f"{res.camera} {iso_utc(res.t)} frame={res.status} system={res.system_status}",
                (4, h + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
    cv2.putText(canvas, f"card={res.card_status} stage={res.stage} days_since_casing={day} "
                f"regions={len(res.regions)} flagged={len(res.flagged_regions)}",
                (4, h + 32), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
    return Image.fromarray(canvas)


def _atomic_save(im: Image.Image, path: pathlib.Path) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".jpg")
    os.close(fd)
    try:
        im.save(tmp, "JPEG", quality=88)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def save_annotated(im: Image.Image, directory: pathlib.Path, camera: str, t: float, stamped: bool = True) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    stamp = iso_utc(t).replace("-", "").replace(":", "").replace("T", "_").rstrip("Z")
    if stamped:
        _atomic_save(im, directory / f"{camera}_{stamp}_annot.jpg")
    _atomic_save(im, directory / f"{camera}_latest_annot.jpg")
