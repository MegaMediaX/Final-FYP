"""CSV logs and status.json schema 2 (design 7.3). Live files are written atomically."""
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

from .config import Config
from .geometry import Geometry
from .ingest import iso_utc
from .machine import STATE_NAMES
from .results import FLAG_LABELS, FrameResult
from .state import CamState
from .system import combine_status, recommended_action

FRAME_COLUMNS = [
    "timestamp", "file", "camera", "frame_status", "card_status", "stage", "days_since_casing",
    "W_r", "W_g", "W_b", "K_r", "K_g", "K_b", "veil", "reference_age_h", "reanchored", "ok_share_24h",
    "valid_subcells", "n_green_active", "n_white_active", "n_regions", "n_flagged_regions",
    "system_status", "alarm_latched", "degraded", "message",
]
CELL_COLUMNS = [
    "timestamp", "camera", "cell_id", "row", "col", "n_valid", "mean_r", "mean_g", "mean_b",
    "area_white_mm2", "area_green_mm2", "rate_white_mm2_day", "rate_green_mm2_day", "label",
]
REGION_COLUMNS = [
    "timestamp", "camera", "region_id", "rule", "n_subcells", "area_mm2", "G1_mm2_day", "G2_mm2_day",
    "slope24_mm2_day", "diffuse_mm2", "n_caps", "state", "label",
]


def _fmt(v: Any) -> Any:
    if v is None or (isinstance(v, (float, np.floating)) and not math.isfinite(v)):
        return ""
    if isinstance(v, (bool, np.bool_)):
        return int(v)
    if isinstance(v, (float, np.floating)):
        return f"{float(v):.6g}"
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
    w = res.white if res.white is not None else (None,) * 3
    k = res.black if res.black is not None else (None,) * 3
    return {
        "timestamp": iso_utc(res.t), "file": res.file, "camera": res.camera, "frame_status": res.status,
        "card_status": res.card_status, "stage": res.stage, "days_since_casing": res.days_since_casing,
        "W_r": w[0], "W_g": w[1], "W_b": w[2], "K_r": k[0], "K_g": k[1], "K_b": k[2], "veil": res.veil,
        "reference_age_h": res.reference_age_h, "reanchored": res.reanchored, "ok_share_24h": res.ok_share_24h,
        "valid_subcells": res.valid_subcells, "n_green_active": res.n_green_active,
        "n_white_active": res.n_white_active, "n_regions": len(res.regions),
        "n_flagged_regions": len(res.flagged_regions), "system_status": res.system_status,
        "alarm_latched": res.alarm.latched, "degraded": res.degraded, "message": res.message,
    }


def cell_rows(res: FrameResult, geo: Geometry) -> list[dict]:
    c = res.cells
    if c is None:
        return []
    rows = []
    for r in range(geo.cell_shape[0]):
        for col in range(geo.cell_shape[1]):
            rows.append({
                "timestamp": iso_utc(res.t), "camera": res.camera, "cell_id": geo.cell_id(r, col), "row": r,
                "col": col, "n_valid": int(c.n_valid[r, col]), "mean_r": c.mean[r, col, 0],
                "mean_g": c.mean[r, col, 1], "mean_b": c.mean[r, col, 2], "area_white_mm2": c.area_w[r, col],
                "area_green_mm2": c.area_g[r, col], "rate_white_mm2_day": c.rate_w[r, col],
                "rate_green_mm2_day": c.rate_g[r, col], "label": c.labels[r, col]})
    return rows


def region_rows(res: FrameResult) -> list[dict]:
    return [{"timestamp": iso_utc(res.t), "camera": res.camera, "region_id": r.machine_id, "rule": r.rule,
             "n_subcells": r.n_sub, "area_mm2": r.area, "G1_mm2_day": r.g1, "G2_mm2_day": r.g2,
             "slope24_mm2_day": r.g24, "diffuse_mm2": r.diffuse, "n_caps": r.n_caps,
             "state": STATE_NAMES[r.state], "label": r.label} for r in res.regions]


def _num(v) -> float | None:
    return None if v is None or not math.isfinite(float(v)) else round(float(v), 3)


def region_entry(reg, state: CamState, geo: Geometry) -> dict:
    table = state.table_green if reg.rule == "green" else state.table_white
    since = table.get(reg.machine_id, {}).get("since")
    k = geo.k
    cells = sorted({geo.cell_id(int(y) // k, int(x) // k) for y, x in zip(*np.nonzero(reg.mask))})
    return {"id": reg.machine_id, "rule": reg.rule, "label": reg.label, "area_mm2": _num(reg.area),
            "rate_mm2_per_day": _num(reg.g24), "since": None if since is None else iso_utc(since), "cells": cells}


def camera_entry(state: CamState, last: FrameResult, ok: FrameResult | None, geo: Geometry,
                 carried: list | None) -> dict:
    counts = {"ok": 0, "rejected": 0, "global_event": 0}
    for _, st in state.recent:
        key = "ok" if st == "OK" else "global_event" if st == "GLOBAL_EVENT" else (
            "rejected" if st.startswith(("REJECT", "SUPPRESSED")) else None)
        if key:
            counts[key] += 1
    flagged = ([region_entry(r, state, geo) for r in ok.flagged_regions] if ok is not None else (carried or []))
    watch = [] if ok is None else [region_entry(r, state, geo) for r in ok.regions if r.label == "WATCH"]
    a = last.alarm
    return {
        "camera": state.camera, "status": last.system_status, "message": last.message,
        "degraded": last.degraded, "degraded_reason": state.degraded,
        "recommended_action": last.action, "card_status": last.card_status, "last_frame": iso_utc(last.t),
        "last_ok_frame": None if state.last_ok_t is None else iso_utc(state.last_ok_t),
        "days_since_casing": _num(last.days_since_casing), "stage": last.stage,
        "alarm": {"latched": a.latched, "active": a.active, "type": a.type,
                  "since": None if a.since is None else iso_utc(a.since)},
        "flagged_regions": flagged, "watch_regions": watch, "frame_counts_24h": counts,
    }


def build_status(entries: list[dict], now: dt.datetime) -> dict:
    """status.json (schema 2). The controller contract system_status / recommended_action / updated is unchanged."""
    system = combine_status([e["status"] for e in entries])
    degraded = "; ".join(e["degraded_reason"] for e in entries if e.get("degraded"))
    msgs = [f"{e['camera']}: {e['status']}" + (f" ({e['message']})" if e["message"] else "") for e in entries]
    return {"schema_version": 2, "updated": now.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "system_status": system, "recommended_action": recommended_action(system, degraded),
            "degraded": bool(degraded), "message": "; ".join(msgs), "cameras": entries}


def dumps(obj: dict) -> str:
    return json.dumps(obj, indent=2)
