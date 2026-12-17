"""Frame discovery, UTC epoch timestamps and the events file (design 1 stage 1, 7.3). Read only."""
from __future__ import annotations

import csv
import datetime as dt
import pathlib
import re
import time
from dataclasses import dataclass

import numpy as np
from PIL import Image, UnidentifiedImageError

from .config import Config

EVENT_KINDS = frozenset({"start", "casing", "rebaseline", "watering", "ack", "harvest", "pinning"})
_STAMP = "%Y%m%d_%H%M%S"
_EVENT_STAMP = "%Y-%m-%d %H:%M:%S"
_UTC = dt.timezone.utc


@dataclass(frozen=True)
class FrameRef:
    camera: str
    t: float            # UTC epoch seconds
    path: pathlib.Path


@dataclass(frozen=True)
class Event:
    t: float            # UTC epoch seconds
    camera: str
    kind: str
    note: str


def to_epoch(naive_text: str, fmt: str, utc_offset_hours: float = 0.0) -> float:
    """Parse a local wall-clock string and return UTC epoch seconds."""
    naive = dt.datetime.strptime(naive_text, fmt).replace(tzinfo=_UTC)
    return naive.timestamp() - utc_offset_hours * 3600.0


def iso_utc(t: float) -> str:
    return dt.datetime.fromtimestamp(t, _UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_name(cfg: Config, name: str) -> tuple[str, float] | None:
    off = cfg["input.utc_offset_hours"]
    m = re.match(cfg["input.filename_regex"], name)
    if m:
        try:
            return m.group(1), to_epoch(m.group(2), _STAMP, off)
        except ValueError:
            return None
    m = re.match(cfg["input.index_regex"], name)
    if m:
        epoch = to_epoch(cfg["input.index_epoch"], _EVENT_STAMP, 0.0)   # documented as UTC: no offset (review M7)
        return cfg["input.index_camera"], epoch + int(m.group(1)) * cfg["input.index_interval_hours"] * 3600.0
    return None


def discover_frames(cfg: Config, directory: str | pathlib.Path) -> tuple[FrameRef, ...]:
    """All JPEGs of the configured cameras ordered by (camera, time). Never modifies files."""
    ignore = re.compile(cfg["input.ignore_regex"])
    refs = []
    for path in pathlib.Path(directory).iterdir():
        if path.suffix.lower() not in (".jpg", ".jpeg") or ignore.match(path.name):
            continue
        parsed = _parse_name(cfg, path.name) or (cfg["input.cameras"][0], path.stat().st_mtime)
        if parsed[0] in cfg["input.cameras"]:
            refs.append(FrameRef(parsed[0], parsed[1], path))
    return tuple(sorted(refs, key=lambda r: (r.camera, r.t, r.path.name)))


def load_rgb(path: str | pathlib.Path, expected_size: list[int] | tuple[int, int]) -> np.ndarray | None:
    """Decode to RGB uint8 (H, W, 3); None means REJECT_CORRUPT (undecodable or wrong size)."""
    try:
        with Image.open(path) as im:
            im.load()
            rgb = im.convert("RGB")
    except (OSError, UnidentifiedImageError, ValueError):
        return None
    return np.asarray(rgb, dtype=np.uint8) if rgb.size == tuple(expected_size) else None


def _read_rows(p: pathlib.Path) -> list[dict]:
    text = p.read_text()
    lines = text.split("\n")
    if text and not text.endswith("\n"):
        lines = lines[:-1]  # partial last line: skipped (review L5)
    return list(csv.DictReader(lines))


def load_events(path: str | pathlib.Path, offset_hours: float = 0.0, retries: int = 3) -> tuple[Event, ...]:
    """Parse events.csv (timestamp,camera,event,note). Retries on read errors; bad rows are dropped."""
    p = pathlib.Path(path)
    if not p.is_file():
        return ()
    rows: list[dict] = []
    for attempt in range(retries):
        try:
            rows = _read_rows(p)
            break
        except (OSError, UnicodeDecodeError, csv.Error):
            if attempt == retries - 1:
                return ()
            time.sleep(0.05)
    events = []
    for row in rows:
        try:
            t = to_epoch((row.get("timestamp") or "").strip(), _EVENT_STAMP, offset_hours)
        except ValueError:
            continue
        kind = (row.get("event") or "").strip().lower()
        if kind in EVENT_KINDS:
            events.append(Event(t, (row.get("camera") or "ALL").strip(), kind, (row.get("note") or "").strip()))
    return tuple(sorted(events, key=lambda e: e.t))
