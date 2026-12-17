"""Line parser for the sensor board serial output (read from a file or stdin only).

Formats come from automatic_control_code.ino (print code, read only):
  ALL,t1=..,t2=..,tavg=..,airT=..,rh=..,soil1=..,soil2=..,soil=..,co2=..,co2warm=0|1
  CTRL,mode=AUTO|MANUAL,fan=0|1,hum=0|1,cool=0|1,pump=0|1,fanWhy=-|CO2|RH|CO2+RH
  MODE,AUTO | MODE,MANUAL,cmd=<text> | CMD,unknown=<text> | "=== FYP sensor board" (boot)
A value of ERR means the sensor has no valid reading and is parsed as None.
"""
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Iterable, Iterator, Optional

FLOAT_KEYS = {"t1", "t2", "tavg", "airT", "rh"}
INT_KEYS = {"soil1", "soil2", "soil", "co2", "co2warm"}
ALL_REQUIRED = {"t1", "t2", "airT", "rh", "soil1", "soil2", "co2"}
CTRL_REQUIRED = {"mode", "fan", "hum", "cool", "pump"}
CTRL_FLAGS = ("fan", "hum", "cool", "pump")
FAN_WHY = {"-", "CO2", "RH", "CO2+RH"}
BOOT_MARK = "=== FYP sensor board"

_MARKER = re.compile(r"(?:^|[^A-Za-z0-9])(ALL|CTRL|MODE|CMD),(.*)$")
_TS = re.compile(
    r"^\s*\[?(?P<ts>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?|"
    r"\d{1,2}:\d{2}:\d{2}(?:[.,]\d+)?)\]?\s*(?:->|\||-)?\s*")


@dataclass(frozen=True)
class LogEvent:
    kind: str                      # ALL | CTRL | MODE | CMD_UNKNOWN | BOOT
    lineno: int
    ts: Optional[float]
    data: dict = field(default_factory=dict)
    complete: bool = True
    legacy: bool = False


@dataclass
class ParseStats:
    lines: int = 0
    noise: int = 0
    all: int = 0
    ctrl: int = 0
    mode: int = 0
    cmd_unknown: int = 0
    boot: int = 0
    truncated: int = 0
    legacy: int = 0
    bad_fields: int = 0


def _parse_ts(text):
    if "-" in text:
        dt = datetime.fromisoformat(text.replace(" ", "T")).replace(tzinfo=timezone.utc)
        return dt.timestamp()
    h, m, s = text.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def _split_kv(body):
    pairs = []
    for part in body.split(","):
        if "=" in part:
            k, _, v = part.partition("=")
            pairs.append((k.strip(), v.strip()))
    return pairs


def _num(key, raw):
    """Return (ok, value). ERR gives (True, None)."""
    if raw == "ERR":
        return True, None
    try:
        return True, (float(raw) if key in FLOAT_KEYS else int(raw))
    except ValueError:
        return False, None


def _parse_all(body, stats):
    data, ok_all, legacy = {}, True, False
    for k, raw in _split_kv(body):
        if k == "air":
            k, legacy = "airT", True
        if k not in FLOAT_KEYS | INT_KEYS:
            continue
        ok, val = _num(k, raw)
        if not ok:
            stats.bad_fields += 1
            ok_all = False
            continue
        data[k] = val
    if legacy:
        complete = ok_all and "co2" in data and ALL_REQUIRED <= set(data)
    else:
        complete = ok_all and ALL_REQUIRED | {"tavg", "soil", "co2warm"} <= set(data)
        complete = complete and data["co2warm"] in (0, 1)
    return data, complete, legacy


def _parse_ctrl(body, stats):
    data, complete = {}, True
    for k, raw in _split_kv(body):
        if k == "mode":
            if raw in ("AUTO", "MANUAL"):
                data[k] = raw
        elif k in CTRL_FLAGS:
            if raw in ("0", "1"):
                data[k] = int(raw)
        elif k == "fanWhy":
            if raw in FAN_WHY:
                data[k] = raw
            else:
                complete = False
    legacy = "fanWhy" not in data and complete
    data.setdefault("fanWhy", None)
    return data, complete and CTRL_REQUIRED <= set(data), legacy


def parse_line(line: str, lineno: int = 0, stats: Optional[ParseStats] = None) -> Optional[LogEvent]:
    """Parse one serial text line. Returns None for noise (boot text, blank, garbage)."""
    st = stats if stats is not None else ParseStats()
    st.lines += 1
    text = line.rstrip("\r\n")
    ts = None
    m = _TS.match(text)
    if m:
        ts = _parse_ts(m.group("ts"))
        text = text[m.end():]
    if BOOT_MARK in text:
        st.boot += 1
        return LogEvent("BOOT", lineno, ts)
    m = _MARKER.search(text)
    if not m:
        st.noise += 1
        return None
    tag, body = m.group(1), m.group(2)
    if tag == "ALL":
        data, complete, legacy = _parse_all(body, st)
        st.all += 1
        kind = "ALL"
    elif tag == "CTRL":
        data, complete, legacy = _parse_ctrl(body, st)
        st.ctrl += 1
        kind = "CTRL"
    elif tag == "MODE":
        parts = body.split(",", 1)
        mode = parts[0].strip()
        cmd = parts[1].partition("cmd=")[2] if len(parts) > 1 and "cmd=" in parts[1] else None
        if mode not in ("AUTO", "MANUAL"):
            st.noise += 1
            return None
        st.mode += 1
        return LogEvent("MODE", lineno, ts, {"mode": mode, "cmd": cmd})
    else:  # CMD
        if not body.startswith("unknown="):
            st.noise += 1
            return None
        st.cmd_unknown += 1
        return LogEvent("CMD_UNKNOWN", lineno, ts, {"cmd": body[len("unknown="):]})
    if not complete:
        st.truncated += 1
    if legacy:
        st.legacy += 1
    return LogEvent(kind, lineno, ts, data, complete, legacy)


def parse_lines(lines: Iterable[str], stats: Optional[ParseStats] = None) -> Iterator[LogEvent]:
    """Lazy generator, usable on a file object or sys.stdin."""
    st = stats if stats is not None else ParseStats()
    for n, line in enumerate(lines, 1):
        ev = parse_line(line, n, st)
        if ev is not None:
            yield ev
