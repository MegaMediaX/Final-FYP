"""Host-side reader for the camera board's `IMG` frame stream (WP4).

Wire format (camerascode_controller.ino, read-only reference):
    text lines ...                      boot text, "CAPTURE START", "CAMn says: ...", "ERROR CAMn ..."
    IMG <CAMn> <len>\\n                 header, then exactly <len> raw JPEG bytes
    DONE <CAMn>\\n                      printed right after the bytes (no newline before it)
    CAPTURE END\\n

The link has no checksum, so every frame is checked for JPEG SOI (FFD8) and EOI (FFD9).
The parser is pure (bytes in, events out): it never opens a serial port or any device.

Tolerated protocol conflict (research notes, STATUS issue 1): three command sets exist.
  CAPTURE / CAPTURE_OK,<len> / CAPTURE_FAIL   (camerascode_camera.ino, controller)
  PING / PONG <id>                            (wiring-test sketches)
  SNAP / PHOTO_SAVED / CAMx READY             (earlier local sketch)
Only the first carries image bytes. A bare `CAPTURE_OK,<len>` header (camera wired straight to
the host) is accepted as a frame for `default_camera`. PING/PONG/SNAP lines are classified as
`alt_protocol` text and counted, never treated as frames.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import re
from dataclasses import dataclass
from typing import BinaryIO, Callable, Iterable, Iterator

SOI = b"\xff\xd8"
EOI = b"\xff\xd9"
DEFAULT_MAX_LEN = 2_000_000       # ESP32-CAM VGA JPEGs are about 20-80 kB
MAX_LINE = 4096                   # a header line is < 40 bytes; longer text is garbage
EOI_SLACK = 8                     # tolerate a few pad bytes after FFD9

_HEADER = re.compile(rb"(?:IMG (CAM\d) (\d+)|CAPTURE_OK,(\d+))\r?$")
# Text that can only follow or interrupt a payload; used to detect a short (stalled) frame.
_MARKER = re.compile(rb"ERROR CAM\d |IMG CAM\d \d+\r?\n|CAPTURE (?:START|END)|DONE CAM\d")
_ALT = re.compile(r"^(PING|PONG|SNAP|PHOTO_SAVED|CAM\d READY|READY)\b")

OK, BAD_SOI, BAD_EOI, TRUNCATED = "OK", "BAD_SOI", "BAD_EOI", "TRUNCATED"


@dataclass(frozen=True)
class TextLine:
    text: str
    kind: str  # info | error | alt_protocol


@dataclass(frozen=True)
class Frame:
    camera: str
    data: bytes
    status: str
    declared_len: int

    @property
    def ok(self) -> bool:
        return self.status == OK


Event = TextLine | Frame


def _classify(text: str) -> str:
    if text.startswith("ERROR") or text.startswith("CAPTURE_FAIL"):
        return "error"
    if _ALT.match(text):
        return "alt_protocol"
    return "info"


def check_jpeg(data: bytes) -> tuple[str, bytes]:
    """Return (status, trimmed bytes). Trailing pad after the last FFD9 is cut off."""
    if not data.startswith(SOI):
        return BAD_SOI, data
    tail_from = max(len(data) - EOI_SLACK, 2)
    pos = data.rfind(EOI, tail_from - 1)
    if pos < 0:
        return BAD_EOI, data
    return OK, data[: pos + 2]


class FrameParser:
    """Incremental parser. feed() bytes as they arrive; any chunking gives the same events."""

    def __init__(self, default_camera: str = "CAM1", max_len: int = DEFAULT_MAX_LEN) -> None:
        self.default_camera = default_camera
        self.max_len = max_len
        self._buf = bytearray()
        self._need: tuple[str, int] | None = None   # (camera, declared length) while in payload
        self._scan_from = 0
        self.stats = {"frames_ok": 0, "frames_bad": 0, "errors": 0, "alt_protocol": 0,
                      "bad_headers": 0, "garbage_bytes": 0}

    # -- public -----------------------------------------------------------------------------
    def feed(self, chunk: bytes) -> list[Event]:
        self._buf += chunk
        out: list[Event] = []
        while self._step(out):
            pass
        return out

    def flush(self) -> list[Event]:
        """End of stream: a half-received payload becomes a TRUNCATED frame; leftover text is kept."""
        out: list[Event] = []
        if self._need is not None:
            cam, declared = self._need
            self._emit_frame(out, Frame(cam, bytes(self._buf), TRUNCATED, declared))
            self._need, self._buf = None, bytearray()
        elif self._buf:
            self._emit_text(out, bytes(self._buf))
            self._buf = bytearray()
        return out

    # -- internals --------------------------------------------------------------------------
    def _step(self, out: list[Event]) -> bool:
        return self._step_payload(out) if self._need is not None else self._step_line(out)

    def _step_line(self, out: list[Event]) -> bool:
        nl = self._buf.find(b"\n")
        if nl < 0:
            if len(self._buf) > MAX_LINE:               # binary noise without newlines
                self.stats["garbage_bytes"] += len(self._buf) - 64
                del self._buf[:-64]
            return False
        line = bytes(self._buf[:nl])
        del self._buf[: nl + 1]
        m = _HEADER.search(line)
        if m is None:
            self._emit_text(out, line)
            return True
        self._emit_text(out, line[: m.start()])          # boot text glued before the header
        cam = m.group(1).decode() if m.group(1) else self.default_camera
        declared = int(m.group(2) or m.group(3))
        if declared <= 0 or declared > self.max_len:
            self.stats["bad_headers"] += 1
            out.append(TextLine(f"bad length in header: {line.decode(errors='replace').strip()}", "error"))
            return True
        self._need, self._scan_from = (cam, declared), 0
        return True

    def _step_payload(self, out: list[Event]) -> bool:
        cam, declared = self._need                        # type: ignore[misc]
        m = _MARKER.search(self._buf, self._scan_from)
        if m is not None and m.start() < declared:       # control text inside the payload: short frame
            data = bytes(self._buf[: m.start()])
            del self._buf[: m.start()]
            self._need = None
            self._emit_frame(out, Frame(cam, data, TRUNCATED, declared))
            return True
        if len(self._buf) < declared:
            self._scan_from = max(0, len(self._buf) - 32)
            return False
        raw = bytes(self._buf[:declared])
        del self._buf[:declared]
        self._need = None
        status, data = check_jpeg(raw)
        self._emit_frame(out, Frame(cam, data, status, declared))
        return True

    def _emit_frame(self, out: list[Event], frame: Frame) -> None:
        self.stats["frames_ok" if frame.ok else "frames_bad"] += 1
        out.append(frame)

    def _emit_text(self, out: list[Event], raw: bytes) -> None:
        text = raw.decode("utf-8", errors="replace").strip()
        text = "".join(c for c in text if c.isprintable())
        if not text:
            return
        kind = _classify(text)
        if kind == "error":
            self.stats["errors"] += 1
        elif kind == "alt_protocol":
            self.stats["alt_protocol"] += 1
        out.append(TextLine(text, kind))


def iter_events(stream: BinaryIO, chunk_size: int = 4096, parser: FrameParser | None = None) -> Iterator[Event]:
    """Parse a binary file-like object (file, stdin buffer, BytesIO) to the end."""
    parser = parser or FrameParser()
    while True:
        chunk = stream.read(chunk_size)
        if not chunk:
            break
        yield from parser.feed(chunk)
    yield from parser.flush()


# ---------------------------------------------------------------------------------------------
class FrameSaver:
    """Writes valid frames as <photos>/CAMn_YYYYMMDD_HHMMSS.jpg (design.md 4.1 naming contract).

    Every write is atomic (temp file + os.replace). `latest_CAMn.jpg` is refreshed too; the
    detector ignores `latest_*` (input.ignore_regex). A name clash within the same second moves
    the stamp forward one second, so no frame is overwritten and the order is preserved.
    """

    STAMP = "%Y%m%d_%H%M%S"

    def __init__(self, photos_dir: str | os.PathLike, clock: Callable[[], dt.datetime] = dt.datetime.now,
                 reject_dir: str | os.PathLike | None = None, write_latest: bool = True,
                 index_size: int = 12) -> None:
        self.photos = pathlib.Path(photos_dir)
        self.photos.mkdir(parents=True, exist_ok=True)
        self.clock = clock
        self.reject_dir = pathlib.Path(reject_dir) if reject_dir else None
        self.write_latest = write_latest
        self.index_size = index_size
        self._recent: dict[str, list[str]] = {}
        self.saved: list[pathlib.Path] = []
        self.rejected = 0

    def save(self, frame: Frame) -> pathlib.Path | None:
        if not frame.ok:
            self.rejected += 1
            if self.reject_dir and frame.data:
                self.reject_dir.mkdir(parents=True, exist_ok=True)
                stamp = self.clock().strftime(self.STAMP)
                n = len(list(self.reject_dir.iterdir()))
                _atomic_write(self.reject_dir / f"{frame.camera}_{stamp}_{frame.status}_{n}.bin", frame.data)
            return None
        ts = self.clock().replace(microsecond=0)
        path = self.photos / f"{frame.camera}_{ts.strftime(self.STAMP)}.jpg"
        while path.exists():
            ts += dt.timedelta(seconds=1)
            path = self.photos / f"{frame.camera}_{ts.strftime(self.STAMP)}.jpg"
        _atomic_write(path, frame.data)
        if self.write_latest:
            _atomic_write(self.photos / f"latest_{frame.camera}.jpg", frame.data)
        self.saved.append(path)
        self._update_index(frame.camera, path.name)
        return path

    def _update_index(self, camera: str, name: str) -> None:
        recent = self._recent.setdefault(camera, [])
        recent.append(name)
        del recent[: -self.index_size]
        payload = {"updated": self.clock().isoformat(timespec="seconds"), "frames": self._recent}
        _atomic_write(self.photos / "frames_index.js",
                      ("window.FRAMES_INDEX = " + json.dumps(payload) + ";\n").encode())


def _atomic_write(path: pathlib.Path, data: bytes) -> None:
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as fh:
        fh.write(data)
    os.replace(tmp, path)


def ingest(events: Iterable[Event], saver: FrameSaver, log: Callable[[str], None] = lambda _m: None) -> int:
    """Save every valid frame; return how many were saved."""
    count = 0
    for ev in events:
        if isinstance(ev, TextLine):
            log(f"[{ev.kind}] {ev.text}")
        elif saver.save(ev) is not None:
            count += 1
        else:
            log(f"[reject] {ev.camera} {ev.status} ({len(ev.data)} of {ev.declared_len} bytes)")
    return count


_DEVICE = re.compile(r"^(/dev/(tty|cu\.|serial|rfcomm)|COM\d+|\\\\\.\\)", re.I)


def open_source(spec: str) -> BinaryIO:
    """'-' is stdin, otherwise a regular file. Serial devices are refused on purpose."""
    import sys
    if spec == "-":
        return sys.stdin.buffer
    if _DEVICE.match(spec):
        raise ValueError(f"refusing to open device {spec!r}: pipe a capture file or stdin instead")
    return open(spec, "rb")


def make_clock(start: str | None, step_seconds: float) -> Callable[[], dt.datetime]:
    """Real clock, or a replay clock: `start` then +step_seconds per call (recorded streams)."""
    if start is None:
        return dt.datetime.now
    state = {"t": dt.datetime.fromisoformat(start) - dt.timedelta(seconds=step_seconds)}

    def tick() -> dt.datetime:
        state["t"] += dt.timedelta(seconds=step_seconds)
        return state["t"]
    return tick


def main(argv: list[str] | None = None) -> int:
    import argparse
    import sys
    p = argparse.ArgumentParser(prog="frame_reader", description=__doc__.split("\n")[0])
    p.add_argument("--input", required=True, help="byte-stream file, or - for stdin (never a serial port)")
    p.add_argument("--photos", default="photos", help="output folder read by molddet")
    p.add_argument("--camera", default="CAM1", help="camera for bare CAPTURE_OK headers")
    p.add_argument("--keep-rejects", help="folder for corrupt frames (default: drop them)")
    p.add_argument("--start", help="replay clock start, ISO time (default: real clock)")
    p.add_argument("--step", type=float, default=1.0, help="replay seconds between frames")
    p.add_argument("--quiet", action="store_true")
    a = p.parse_args(argv)
    try:
        src = open_source(a.input)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    parser = FrameParser(default_camera=a.camera)
    saver = FrameSaver(a.photos, make_clock(a.start, a.step), reject_dir=a.keep_rejects)
    with src:
        n = ingest(iter_events(src, parser=parser), saver, (lambda _m: None) if a.quiet else print)
    print(f"saved {n} frame(s), rejected {saver.rejected}; stats {parser.stats}")
    if parser.stats["alt_protocol"]:
        print("warning: PING/PONG/SNAP-style lines seen; camera and controller may run mismatched firmware")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
