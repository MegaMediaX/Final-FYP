"""Annotated JPEG (design 4.4): original frame, cell outlines, sub-cell dots, text bar."""
from __future__ import annotations

import datetime as dt
import os
import pathlib
import tempfile

import numpy as np
from PIL import Image, ImageDraw

from .cells import FLAGGED, WATCH
from .config import Config
from .results import FrameResult
from .state import CameraState

BAR_PX = 40
MAGENTA, RED, YELLOW, CYAN, GREY = (255, 0, 255), (230, 0, 0), (255, 220, 0), (0, 220, 220), (90, 90, 90)


def _cell_box(grid, r: int, c: int, sub: int) -> tuple[int, int, int, int]:
    x0, y0 = grid.roi[0] + c * grid.k * sub, grid.roi[1] + r * grid.k * sub
    return x0, y0, x0 + grid.k * sub, y0 + grid.k * sub


def _dashed(draw: ImageDraw.ImageDraw, box, colour) -> None:
    x0, y0, x1, y1 = box
    for x in range(x0, x1, 8):
        draw.line([(x, y0), (min(x + 4, x1), y0)], fill=colour)
        draw.line([(x, y1), (min(x + 4, x1), y1)], fill=colour)
    for y in range(y0, y1, 8):
        draw.line([(x0, y), (x0, min(y + 4, y1))], fill=colour)
        draw.line([(x1, y), (x1, min(y + 4, y1))], fill=colour)


def _outline(draw, box, label: str, g_state: int, w_state: int) -> None:
    if label == "TRICHODERMA_CONFIRMED":
        draw.rectangle(box, outline=RED, width=3)
        inner = (box[0] + 3, box[1] + 3, box[2] - 3, box[3] - 3)
        draw.rectangle(inner, outline=MAGENTA, width=1)
    elif label == "GREEN_MOLD":
        draw.rectangle(box, outline=RED, width=3)
    elif label == "WHITE_ANOMALY":
        draw.rectangle(box, outline=MAGENTA, width=3)
    elif label == "UNKNOWN":
        _dashed(draw, box, GREY)
    elif g_state == WATCH or w_state == WATCH:
        draw.rectangle(box, outline=YELLOW, width=1)


def annotate(rgb: np.ndarray, state: CameraState, res: FrameResult, cfg: Config) -> Image.Image:
    sub, grid = cfg["grid.subcell_px"], state.grid
    h, w = rgb.shape[:2]
    canvas = Image.new("RGB", (w, h + BAR_PX), (20, 20, 20))
    canvas.paste(Image.fromarray(rgb), (0, 0))
    draw = ImageDraw.Draw(canvas, "RGBA")
    nr, nc = grid.cell_shape
    for r in range(nr):
        for c in range(nc):
            box = _cell_box(grid, r, c, sub)
            if grid.excluded[r, c]:
                draw.rectangle(box, fill=(60, 60, 60, 150))
            draw.rectangle(box, outline=(50, 50, 50, 255), width=1)
            _outline(draw, box, str(res.labels[r, c]), int(res.state_green[r, c]), int(res.state_white[r, c]))
            tag = _tag(res, r, c)
            if tag:
                draw.text((box[0] + 3, box[1] + 2), tag, fill=(255, 255, 255, 255))
    for mask, colour in ((state.white & ~state.mushroom, MAGENTA), (state.green, RED), (state.mushroom, CYAN)):
        for sr, sc in zip(*np.nonzero(mask)):
            cx, cy = grid.roi[0] + sc * sub + sub // 2, grid.roi[1] + sr * sub + sub // 2
            draw.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=colour)
    if cfg["reference.mode"] == "card":
        for key in ("white_rect", "black_rect"):
            draw.rectangle(cfg[f"reference.{key}"], outline=(0, 90, 255, 255), width=2)
    draw.text((4, h + 4), _bar_text(res)[0], fill=(255, 255, 255))
    draw.text((4, h + 20), _bar_text(res)[1], fill=(200, 200, 200))
    return canvas


def _tag(res: FrameResult, r: int, c: int) -> str:
    if res.cells is None:
        return ""
    if res.state_white[r, c] == FLAGGED:
        return f"r{r}c{c} W {_rate(res.cells.rate_w[r, c])}"
    if res.state_green[r, c] == FLAGGED:
        return f"r{r}c{c} G {_rate(res.cells.rate_g[r, c])}"
    return ""


def _rate(v: float) -> str:
    return "n/a" if not np.isfinite(v) else f"{v:.2f}/d"


def _bar_text(res: FrameResult) -> tuple[str, str]:
    day = "-" if res.days_since_casing is None else f"{res.days_since_casing:.1f}"
    g = "-" if res.gains is None else "/".join(f"{x:.2f}" for x in res.gains)
    return (f"{res.camera} {res.timestamp:%Y-%m-%d %H:%M:%S} frame={res.status} system={res.system_status}",
            f"days_since_casing={day} gains={g} flagged: green={int(res.flag_green.sum())} white={int(res.flag_white.sum())}")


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


def save_annotated(im: Image.Image, directory: pathlib.Path, camera: str, ts: dt.datetime,
                   write_stamped: bool = True) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    if write_stamped:
        _atomic_save(im, directory / f"{camera}_{ts:%Y%m%d_%H%M%S}_annot.jpg")
    _atomic_save(im, directory / f"{camera}_latest_annot.jpg")
