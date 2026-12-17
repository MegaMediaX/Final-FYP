"""Turn parsed events into tidy rows (one per 5 s ALL+CTRL cycle) and CSV."""
import csv
from dataclasses import dataclass, field
from typing import List

SAMPLE_PERIOD_S = 5.0
DAY_S = 86400.0
ROW_COLUMNS = ["row", "boot", "t_s", "t1", "t2", "tavg", "airT", "rh", "soil1", "soil2", "soil",
               "co2", "co2warm", "mode", "fan", "hum", "cool", "pump", "fanWhy", "temp_ctrl"]
EVENT_COLUMNS = ["kind", "t_s", "after_row", "mode", "cmd"]
SENSOR_FIELDS = ["t1", "t2", "tavg", "airT", "rh", "soil1", "soil2", "soil", "co2", "co2warm"]
CTRL_FIELDS = ["mode", "fan", "hum", "cool", "pump", "fanWhy"]


@dataclass
class Table:
    rows: List[dict] = field(default_factory=list)
    events: List[dict] = field(default_factory=list)
    dropped: int = 0          # incomplete (truncated/corrupt) ALL or CTRL lines not used


class _Clock:
    """Uses line timestamps when present, else a synthetic 5 s tick (continuous over resets)."""
    def __init__(self):
        self.last = None
        self.day = 0.0
        self.prev_raw = None

    def now(self, ts):
        if ts is None:
            self.last = 0.0 if self.last is None else self.last + SAMPLE_PERIOD_S
            return self.last
        if self.prev_raw is not None and self.prev_raw - ts > DAY_S / 2:
            self.day += DAY_S
        self.prev_raw = ts
        self.last = ts + self.day
        return self.last

    def peek(self):
        return 0.0 if self.last is None else self.last


def _new_row(index, boot, t_s):
    row = {"row": index, "boot": boot, "t_s": t_s, "temp_ctrl": None}
    row.update({k: None for k in SENSOR_FIELDS + CTRL_FIELDS})
    return row


def _temp_ctrl(row):
    return row["airT"] if row["airT"] is not None else row["tavg"]


def build_table(events) -> Table:
    t, clock, boot, pending = Table(), _Clock(), 0, False
    for ev in events:
        if ev.kind == "BOOT":
            boot += 1
            pending = False
            t.events.append({"kind": "BOOT", "t_s": clock.peek(), "after_row": len(t.rows),
                             "mode": None, "cmd": None})
        elif ev.kind in ("MODE", "CMD_UNKNOWN"):
            t.events.append({"kind": ev.kind, "t_s": clock.peek(),
                             "after_row": len(t.rows), "mode": ev.data.get("mode"),
                             "cmd": ev.data.get("cmd")})
        elif ev.kind == "ALL":
            if not ev.complete:
                t.dropped += 1
                pending = False
                continue
            row = _new_row(len(t.rows), boot, clock.now(ev.ts))
            row.update({k: ev.data.get(k) for k in SENSOR_FIELDS})
            row["temp_ctrl"] = _temp_ctrl(row)
            t.rows.append(row)
            pending = True
        elif ev.kind == "CTRL":
            if not ev.complete:
                t.dropped += 1
                continue
            if pending:
                row = t.rows[-1]
            else:
                row = _new_row(len(t.rows), boot, clock.now(ev.ts))
                t.rows.append(row)
            row.update({k: ev.data.get(k) for k in CTRL_FIELDS})
            pending = False
    return t


def _cell(v):
    return "" if v is None else v


def write_csv(rows, fh):
    w = csv.writer(fh, lineterminator="\n")
    w.writerow(ROW_COLUMNS)
    for r in rows:
        w.writerow([_cell(r[c]) for c in ROW_COLUMNS])


def write_events_csv(events, fh):
    w = csv.writer(fh, lineterminator="\n")
    w.writerow(EVENT_COLUMNS)
    for e in events:
        w.writerow([_cell(e[c]) for c in EVENT_COLUMNS])
