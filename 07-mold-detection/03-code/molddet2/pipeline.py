"""Directory replay/processing with persisted state: ingest -> detector -> outputs. Restart-safe."""
from __future__ import annotations

import datetime as dt
import json
import pathlib
from dataclasses import dataclass
from itertools import groupby

from .annotate import annotate, save_annotated
from .config import Config
from .detector import process_frame
from .events import apply_due_events
from .geometry import build_geometry
from .ingest import discover_frames, load_events, load_rgb
from .outputs import (CELL_COLUMNS, FRAME_COLUMNS, REGION_COLUMNS, append_csv, atomic_write_text, build_status,
                      camera_entry, cell_rows, dumps, frame_row, region_rows, write_csv_header)
from .persist import StateError, load_state, save_state
from .results import FrameResult
from .state import CamState, new_state


@dataclass(frozen=True)
class PipelineRun:
    results: dict[str, tuple[FrameResult, ...]]
    states: dict[str, CamState]


def _events_path(cfg: Config, frames_dir: pathlib.Path, override) -> pathlib.Path:
    p = pathlib.Path(override or cfg["input.events_file"])
    return p if p.is_absolute() or override else frames_dir / p


def _carried_flags(out_dir: pathlib.Path, camera: str) -> list | None:
    try:
        for e in json.loads((out_dir / "status.json").read_text()).get("cameras", []):
            if e.get("camera") == camera:
                return e.get("flagged_regions")
    except (OSError, ValueError):
        pass
    return None


def run_pipeline(cfg: Config, frames_dir, out_dir, events_file=None, write_images: bool = True,
                 fresh: bool = False) -> PipelineRun:
    """Process every new frame. With saved state (and not `fresh`) frames at or before the saved time are skipped,
    logs are appended, and the result equals an uninterrupted run."""
    frames_dir, out_dir = pathlib.Path(frames_dir), pathlib.Path(out_dir)
    refs = discover_frames(cfg, frames_dir)
    events = load_events(_events_path(cfg, frames_dir, events_file), cfg["input.utc_offset_hours"])
    geo = build_geometry(cfg)
    results: dict[str, list[FrameResult]] = {}
    states: dict[str, CamState] = {}
    entries: dict[str, dict] = {}
    every = max(int(cfg["output.annotate_every"]), 1)
    for camera, group in groupby(refs, key=lambda r: r.camera):
        spath = out_dir / "state" / f"{camera}.npz"
        saved = None if fresh else load_state(spath)
        if saved is None and not fresh and spath.is_file():
            raise StateError(f"{spath} exists but cannot be read (corrupt or another format). Fix or remove it, "
                             "or run with --fresh to start over (this truncates the logs).")
        state = saved or new_state(camera, geo)
        cursor = 0 if saved is None else sum(1 for e in events if state.last_t is not None and e.t <= state.last_t)
        flog, clog, rlog = (out_dir / "log" / f"{camera}_{k}.csv" for k in ("frames", "cells", "regions"))
        if saved is None:
            for path, cols in ((flog, FRAME_COLUMNS), (clog, CELL_COLUMNS), (rlog, REGION_COLUMNS)):
                write_csv_header(path, cols)
        results[camera], last_ok, carried = [], None, _carried_flags(out_dir, camera)
        for n, ref in enumerate(group):
            if saved is not None and state.last_t is not None and ref.t <= state.last_t:
                continue
            state, cursor = apply_due_events(state, events, cursor, ref.t, geo, cfg)
            rgb = load_rgb(ref.path, cfg["input.expected_size"])
            state, res = process_frame(state, cfg, geo, rgb, ref.t, ref.path.name)
            results[camera].append(res)
            last_ok = res if res.status == "OK" else last_ok
            append_csv(flog, FRAME_COLUMNS, [frame_row(res)])
            append_csv(clog, CELL_COLUMNS, cell_rows(res, geo))
            append_csv(rlog, REGION_COLUMNS, region_rows(res))
            if write_images and rgb is not None:
                save_annotated(annotate(rgb, res, geo, cfg), out_dir / "annotated", camera, ref.t, n % every == 0)
            if cfg["output.write_state"]:
                save_state(state, spath)
            entries[camera] = camera_entry(state, res, last_ok, geo, carried)
            atomic_write_text(out_dir / "status.json", dumps(build_status(list(entries.values()), dt.datetime.now(dt.timezone.utc))))
        states[camera] = state
    if not entries:
        atomic_write_text(out_dir / "status.json", dumps({
            "schema_version": 2, "updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "system_status": "OK", "recommended_action": "none", "message": "no new frames", "cameras": []}))
    return PipelineRun({k: tuple(v) for k, v in results.items()}, states)
