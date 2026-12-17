"""CSV logs and status.json (design 4.2, 4.3, 4.6). All writes of live files are atomic."""
from __future__ import annotations

import csv
import datetime as dt
import json
import math
import os
import pathlib
import tempfile
from typing import Any

import numpy as np

from .cells import FLAGGED, WATCH
from .config import Config
from .grid import GridSpec
from .results import FrameResult
from .state import CameraState
from .system import combine_status, recommended_action

FRAME_COLUMNS = [
    "timestamp", "file", "camera", "frame_status", "days_since_casing", "gain_r", "gain_g", "gain_b",
    "tint", "veil", "texture_shift", "bed_white_shift", "valid_subcells", "global_jump_frac",
    "n_green_active", "n_white_active", "n_mushroom", "n_cells_watch", "n_cells_green",
    "n_cells_white", "system_status", "alarm_latched",
]
CELL_COLUMNS = [
    "timestamp", "camera", "cell_id", "row", "col", "n_valid", "mean_r", "mean_g", "mean_b",
    "L_r", "L_g", "L_b", "gs_max", "e_max", "area_green", "area_white", "rate_green", "rate_white",
    "n_mushroom", "state_green", "state_white", "count_on", "count_off", "label",
]
STATE_NAMES = {0: "CLEAR", 1: "WATCH", 2: "FLAGGED"}


def _fmt(v: Any) -> Any:
    if v is None or (isinstance(v, (float, np.floating)) and not math.isfinite(v)):
        return ""
    if isinstance(v, (bool, np.bool_)):
        return int(v)
    if isinstance(v, (float, np.floating)):
        return f"{float(v):.6g}" if abs(v) < 1e-3 and v != 0 else f"{float(v):.6f}".rstrip("0").rstrip(".") or "0"
    return v


def write_csv_header(path: pathlib.Path, columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as fh:
        csv.writer(fh).writerow(columns)


def append_csv(path: pathlib.Path, columns: list[str], rows: list[dict]) -> None:
    with path.open("a", newline="") as fh:
        w = csv.writer(fh)
        for row in rows:
            w.writerow([_fmt(row.get(c)) for c in columns])


def atomic_write_text(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "w") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def frame_row(res: FrameResult) -> dict:
    g = res.gains if res.gains is not None else (None, None, None)
    return {
        "timestamp": res.timestamp.isoformat(), "file": res.file, "camera": res.camera,
        "frame_status": res.status, "days_since_casing": res.days_since_casing,
        "gain_r": g[0], "gain_g": g[1], "gain_b": g[2], "tint": res.tint, "veil": res.veil,
        "texture_shift": res.texture_shift, "bed_white_shift": res.bed_white_shift,
        "valid_subcells": res.valid_subcells, "global_jump_frac": res.global_jump_frac,
        "n_green_active": res.n_green_active, "n_white_active": res.n_white_active,
        "n_mushroom": res.n_mushroom,
        "n_cells_watch": int(((res.state_green == WATCH) | (res.state_white == WATCH)).sum()),
        "n_cells_green": int(res.flag_green.sum()), "n_cells_white": int(res.flag_white.sum()),
        "system_status": res.system_status, "alarm_latched": res.alarm.latched,
    }


def cell_rows(res: FrameResult, grid: GridSpec) -> list[dict]:
    c = res.cells
    if c is None:
        return []
    rows = []
    for r in range(grid.cell_shape[0]):
        for col in range(grid.cell_shape[1]):
            rows.append({
                "timestamp": res.timestamp.isoformat(), "camera": res.camera,
                "cell_id": grid.cell_id(r, col), "row": r, "col": col, "n_valid": int(c.n_valid[r, col]),
                "mean_r": c.mean[r, col, 0], "mean_g": c.mean[r, col, 1], "mean_b": c.mean[r, col, 2],
                "L_r": c.L[r, col, 0], "L_g": c.L[r, col, 1], "L_b": c.L[r, col, 2],
                "gs_max": c.gs_max[r, col], "e_max": c.e_max[r, col],
                "area_green": c.area_g[r, col], "area_white": c.area_w[r, col],
                "rate_green": c.rate_g[r, col], "rate_white": c.rate_w[r, col],
                "n_mushroom": int(c.n_mushroom[r, col]),
                "state_green": "UNKNOWN" if not c.known[r, col] else STATE_NAMES[int(c.state_g[r, col])],
                "state_white": "UNKNOWN" if not c.known[r, col] else STATE_NAMES[int(c.state_w[r, col])],
                "count_on": f"{c.count_on_w[r, col]}/{c.count_on_g[r, col]}",
                "count_off": f"{c.count_off_w[r, col]}/{c.count_off_g[r, col]}",
                "label": res.labels[r, col],
            })
    return rows


def _iso(h: float) -> str:
    return dt.datetime.fromtimestamp(h * 3600.0).isoformat(timespec="seconds")


def _flagged_cells(state: CameraState, ok: FrameResult | None) -> list[dict]:
    out = []
    for rule, mach in (("green", state.m_green), ("white", state.m_white)):
        for r, c in zip(*np.nonzero(mach.state == FLAGGED)):
            area = rate = None
            if ok is not None and ok.cells is not None:
                area = ok.cells.area_g[r, c] if rule == "green" else ok.cells.area_w[r, c]
                rate = ok.cells.rate_g[r, c] if rule == "green" else ok.cells.rate_w[r, c]
            out.append({"cell": state.grid.cell_id(int(r), int(c)), "type": rule,
                        "since": _iso(mach.since[r, c]), "area": _num(area), "rate_per_day": _num(rate),
                        "label": "GREEN_MOLD" if rule == "green" else "WHITE_ANOMALY"})
    return out


def _num(v) -> float | None:
    return None if v is None or not math.isfinite(float(v)) else round(float(v), 4)


def _camera_entry(state: CameraState, last: FrameResult, ok: FrameResult | None) -> dict:
    ts = last.timestamp
    last_ok = state.last_ok
    base = state.baseline
    counts = {"ok": 0, "rejected": 0, "global_event": 0}
    for _, st in state.recent:
        key = "ok" if st == "OK" else "global_event" if st == "GLOBAL_EVENT" else (
            "rejected" if st.startswith(("REJECT", "SUPPRESSED")) else None)
        if key:
            counts[key] += 1
    watch = np.nonzero((state.m_green.state == WATCH) | (state.m_white.state == WATCH))
    a = state.alarm
    return {
        "camera": state.camera, "status": last.system_status, "message": last.message,
        "last_frame": ts.isoformat(timespec="seconds"),
        "last_ok_frame": last_ok.isoformat(timespec="seconds") if last_ok else None,
        "hours_since_ok": round((ts - last_ok).total_seconds() / 3600, 2) if last_ok else None,
        "baseline": None if base is None else {"event": state.trigger, "frames": base.n_frames,
                                               "set_at": base.set_at.isoformat(timespec="seconds")},
        "days_since_casing": None if last.days_since_casing is None else round(last.days_since_casing, 3),
        "alarm": {"latched": a.latched, "active": a.active, "type": a.type,
                  "since": a.since.isoformat(timespec="seconds") if a.since else None},
        "flagged_cells": _flagged_cells(state, ok),
        "watch_cells": [state.grid.cell_id(int(r), int(c)) for r, c in zip(*watch)],
        "frame_counts_24h": counts,
    }


def build_status(cams: dict[str, tuple[CameraState, FrameResult, FrameResult | None]], cfg: Config,
                 now: dt.datetime) -> dict:
    """status.json content: cams maps camera -> (state, last result, last OK result)."""
    entries = [_camera_entry(s, last, ok) for s, last, ok in cams.values()]
    system = combine_status([e["status"] for e in entries])
    msgs = [f"{e['camera']}: {e['status']}" + (f" ({e['message']})" if e["message"] else "") for e in entries]
    return {"schema_version": 1, "updated": now.isoformat(timespec="seconds"), "system_status": system,
            "recommended_action": recommended_action(system), "message": "; ".join(msgs), "cameras": entries}
