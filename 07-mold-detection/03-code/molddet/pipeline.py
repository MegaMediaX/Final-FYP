"""Directory replay/processing: ingest -> detector -> outputs."""
from __future__ import annotations

import datetime as dt
import pathlib
from dataclasses import dataclass
from itertools import groupby

from .annotate import annotate, save_annotated
from .config import Config
from .detector import process_frame
from .events import apply_due_events
from .grid import build_grid
from .ingest import discover_frames, load_events, load_rgb
from .outputs import (CELL_COLUMNS, FRAME_COLUMNS, append_csv, atomic_write_text, build_status,
                      cell_rows, frame_row, write_csv_header)
from .results import FrameResult
from .state import CameraState, new_state
import json


@dataclass(frozen=True)
class PipelineRun:
    results: dict[str, tuple[FrameResult, ...]]
    states: dict[str, CameraState]


def _events_path(cfg: Config, frames_dir: pathlib.Path, override) -> pathlib.Path:
    p = pathlib.Path(override or cfg["input.events_file"])
    return p if p.is_absolute() or override else frames_dir / p


def run_pipeline(cfg: Config, frames_dir, out_dir, events_file=None, write_images: bool = True) -> PipelineRun:
    frames_dir, out_dir = pathlib.Path(frames_dir), pathlib.Path(out_dir)
    refs = discover_frames(cfg, frames_dir)
    events = load_events(_events_path(cfg, frames_dir, events_file))
    grid = build_grid(cfg)
    results: dict[str, list[FrameResult]] = {}
    states: dict[str, CameraState] = {}
    summaries: dict = {}
    every = max(int(cfg["output.annotate_every"]), 1)
    for camera, group in groupby(refs, key=lambda r: r.camera):
        state, cursor, n = new_state(camera, grid), 0, 0
        flog, clog = out_dir / "log" / f"{camera}_frames.csv", out_dir / "log" / f"{camera}_cells.csv"
        write_csv_header(flog, FRAME_COLUMNS)
        write_csv_header(clog, CELL_COLUMNS)
        results[camera], last_ok = [], None
        for ref in group:
            state, cursor = apply_due_events(state, events, cursor, ref.timestamp, cfg)
            rgb = load_rgb(ref.path, cfg["input.expected_size"])
            state, res = process_frame(state, cfg, rgb, ref.timestamp, ref.path.name)
            results[camera].append(res)
            last_ok = res if res.status == "OK" else last_ok
            append_csv(flog, FRAME_COLUMNS, [frame_row(res)])
            append_csv(clog, CELL_COLUMNS, cell_rows(res, grid))
            if write_images and rgb is not None:
                save_annotated(annotate(rgb, state, res, cfg), out_dir / "annotated", camera, ref.timestamp,
                               write_stamped=(n % every == 0))
            n += 1
            summaries[camera] = (state, res, last_ok)
            atomic_write_text(out_dir / "status.json",
                              json.dumps(build_status(summaries, cfg, dt.datetime.now()), indent=2))
        states[camera] = state
    if not refs:
        atomic_write_text(out_dir / "status.json", json.dumps(
            {"schema_version": 1, "updated": dt.datetime.now().isoformat(timespec="seconds"),
             "system_status": "OK", "recommended_action": "none", "message": "no frames found", "cameras": []}, indent=2))
    return PipelineRun({k: tuple(v) for k, v in results.items()}, states)
