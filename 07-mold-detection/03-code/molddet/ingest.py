"""Frame discovery, timestamp convention and events file (design.md 4.1). Read only."""
from __future__ import annotations

import csv
import datetime as dt
import pathlib
import re
from dataclasses import dataclass

import numpy as np
from PIL import Image, UnidentifiedImageError

from .config import Config

EVENT_KINDS = frozenset({"start", "casing", "rebaseline", "watering", "ack", "harvest"})
_STAMP = "%Y%m%d_%H%M%S"
_EVENT_STAMP = "%Y-%m-%d %H:%M:%S"


@dataclass(frozen=True)
class FrameRef:
    camera: str
    timestamp: dt.datetime
    path: pathlib.Path


@dataclass(frozen=True)
class Event:
    timestamp: dt.datetime
    camera: str
    kind: str
    note: str


def _parse_name(cfg: Config, name: str) -> tuple[str, dt.datetime] | None:
    m = re.match(cfg["input.filename_regex"], name)
    if m:
        try:
            return m.group(1), dt.datetime.strptime(m.group(2), _STAMP)
        except ValueError:
            return None
    m = re.match(cfg["input.index_regex"], name)
    if m:
        epoch = dt.datetime.strptime(cfg["input.index_epoch"], _EVENT_STAMP)
        hours = int(m.group(1)) * cfg["input.index_interval_hours"]
        return cfg["input.index_camera"], epoch + dt.timedelta(hours=hours)
    return None


def _ref_for(cfg: Config, path: pathlib.Path) -> FrameRef | None:
    parsed = _parse_name(cfg, path.name)
    if parsed is None:  # fallback: file modification time, first configured camera
        stamp = dt.datetime.fromtimestamp(path.stat().st_mtime)
        parsed = (cfg["input.cameras"][0], stamp)
    camera, ts = parsed
    return FrameRef(camera, ts, path) if camera in cfg["input.cameras"] else None


def discover_frames(cfg: Config, directory: str | pathlib.Path) -> tuple[FrameRef, ...]:
    """All JPEGs of the configured cameras, ordered by (camera, time). Never modifies files."""
    ignore = re.compile(cfg["input.ignore_regex"])
    refs = []
    for path in pathlib.Path(directory).iterdir():
        if path.suffix.lower() not in (".jpg", ".jpeg") or ignore.match(path.name):
            continue
        ref = _ref_for(cfg, path)
        if ref is not None:
            refs.append(ref)
    return tuple(sorted(refs, key=lambda r: (r.camera, r.timestamp, r.path.name)))


def load_rgb(path: str | pathlib.Path, expected_size: list[int] | tuple[int, int]) -> np.ndarray | None:
    """Decode to RGB uint8 (H, W, 3); None means REJECT_CORRUPT (undecodable or wrong size)."""
    try:
        with Image.open(path) as im:
            im.load()
            rgb = im.convert("RGB")
    except (OSError, UnidentifiedImageError, ValueError):
        return None
    if rgb.size != tuple(expected_size):
        return None
    return np.asarray(rgb, dtype=np.uint8)


def load_events(path: str | pathlib.Path) -> tuple[Event, ...]:
    """Parse events.csv; rows with an unknown event or bad timestamp are dropped."""
    p = pathlib.Path(path)
    if not p.is_file():
        return ()
    events = []
    with p.open(newline="") as fh:
        for row in csv.DictReader(fh):
            try:
                ts = dt.datetime.strptime((row.get("timestamp") or "").strip(), _EVENT_STAMP)
            except ValueError:
                continue
            kind = (row.get("event") or "").strip().lower()
            if kind in EVENT_KINDS:
                events.append(Event(ts, (row.get("camera") or "ALL").strip(),
                                    kind, (row.get("note") or "").strip()))
    return tuple(sorted(events, key=lambda e: e.timestamp))
