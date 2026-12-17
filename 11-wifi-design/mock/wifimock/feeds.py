"""Data feeds for the mock server.

ReplayFeed: a saved serial capture, parsed with the 10-data-logging parser (imported
read-only from its folder, bytecode writing off so nothing is written there).
SyntheticFeed: deterministic made-up data, no files needed.
Both expose status() -> schema-valid dict. Time comes from an injectable clock.
"""
import importlib
import math
import random
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Callable, Iterable, List, Optional

from .status import build_status, empty_status

CYCLE_S = 5.0
FYPLOG_SRC = Path(__file__).resolve().parents[3] / "10-data-logging" / "src"

Clock = Callable[[], float]


def load_fyplog(src: Optional[Path] = None) -> SimpleNamespace:
    """Import fyplog.parse and fyplog.table from 10-data-logging/src without writing to it."""
    path = Path(src) if src is not None else FYPLOG_SRC
    if not (path / "fyplog" / "parse.py").is_file():
        raise ImportError(f"fyplog parser not found under {path}")
    if str(path) not in sys.path:
        sys.path.append(str(path))
    old = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        parse = importlib.import_module("fyplog.parse")
        table = importlib.import_module("fyplog.table")
    finally:
        sys.dont_write_bytecode = old
    return SimpleNamespace(parse=parse, table=table)


def _usable(row: dict) -> bool:
    """Rows from the current firmware format with a CTRL part (legacy rows lack co2warm)."""
    return row.get("co2warm") is not None and row.get("mode") is not None


class ReplayFeed:
    """Plays back table rows at one row per 5 s / speed. After the last row the data ages
    and turns stale, as a board whose sensor loop stopped would (unless loop=True)."""

    def __init__(self, rows: List[dict], *, skipped: int = 0, speed: float = 1.0,
                 clock: Clock = time.monotonic, loop: bool = False):
        if not rows:
            raise ValueError("no usable ALL+CTRL rows in the log")
        if speed <= 0:
            raise ValueError("speed must be > 0")
        self.rows = tuple(rows)
        self.skipped = skipped
        self.speed = speed
        self.loop = loop
        self._clock = clock
        self._start = clock()
        self._seq = self._seq_in_boot(self.rows)

    @staticmethod
    def _seq_in_boot(rows) -> tuple:
        seqs, prev_boot, n = [], None, 0
        for r in rows:
            n = n + 1 if r["boot"] == prev_boot else 1
            prev_boot = r["boot"]
            seqs.append(n)
        return tuple(seqs)

    @classmethod
    def from_lines(cls, lines: Iterable[str], **kw) -> "ReplayFeed":
        fyplog = load_fyplog()
        table = fyplog.table.build_table(fyplog.parse.parse_lines(lines))
        rows = [r for r in table.rows if _usable(r)]
        return cls(rows, skipped=len(table.rows) - len(rows), **kw)

    @classmethod
    def from_file(cls, path, **kw) -> "ReplayFeed":
        with open(path, encoding="utf-8", errors="replace") as fh:
            return cls.from_lines(fh, **kw)

    def _position(self) -> tuple:
        virtual = (self._clock() - self._start) * self.speed
        index = int(virtual // CYCLE_S)
        if self.loop:
            index %= len(self.rows)
            age_virtual = virtual % CYCLE_S
        elif index >= len(self.rows):
            index = len(self.rows) - 1
            age_virtual = virtual - index * CYCLE_S
        else:
            age_virtual = virtual - index * CYCLE_S
        return index, age_virtual / self.speed

    def status(self) -> dict:
        index, age = self._position()
        row, seq = self.rows[index], self._seq[index]
        return build_status(row, seq=seq, age_s=age, uptime_s=int(seq * CYCLE_S + age),
                            boot_count=row["boot"], source="mock-replay")


class SyntheticFeed:
    """Deterministic made-up chamber data with a 10 min pattern: CO2 swing that drives the
    fans, a MANUAL period, a DHT22 ERR period, and the 3 min CO2 warm-up at the start."""

    PERIOD = 120                     # samples (10 min)
    MANUAL = range(60, 72)
    DHT_ERR = range(90, 96)
    WARMUP_SAMPLES = 36              # 3 min

    def __init__(self, seed: int = 0, clock: Clock = time.monotonic):
        self.seed = seed
        self._clock = clock
        self._start = clock()

    def row(self, index: int) -> dict:
        rnd = random.Random(self.seed * 100003 + index)
        phase = 2 * math.pi * (index % self.PERIOD) / self.PERIOD
        t1 = round(22.0 + 2.5 * math.sin(phase) + rnd.uniform(-0.1, 0.1), 2)
        t2 = round(t1 + 0.3, 2)
        air = round((t1 + t2) / 2 + 0.2, 1)
        rh = round(87.0 + 4.0 * math.cos(phase) + rnd.uniform(-0.3, 0.3), 1)
        co2 = int(900 + 250 * math.sin(phase + 1.0) + rnd.randint(-10, 10))
        warm = index < self.WARMUP_SAMPLES
        soil1, soil2 = 66 + rnd.randint(-2, 2), 68 + rnd.randint(-2, 2)
        k = index % self.PERIOD
        if k in self.DHT_ERR:
            air, rh = None, None
        fan_co2 = (not warm) and co2 > 1000
        fan_rh = rh is not None and rh > 95
        why = {(True, True): "CO2+RH", (True, False): "CO2", (False, True): "RH"}.get(
            (fan_co2, fan_rh), "-")
        temp = air if air is not None else round((t1 + t2) / 2, 2)
        return {"boot": 1, "t1": t1, "t2": t2, "tavg": round((t1 + t2) / 2, 2), "airT": air,
                "rh": rh, "soil1": soil1, "soil2": soil2, "soil": (soil1 + soil2) // 2,
                "co2": co2, "co2warm": int(warm),
                "mode": "MANUAL" if k in self.MANUAL else "AUTO",
                "fan": int(fan_co2 or fan_rh), "hum": int(rh is not None and rh < 85),
                "cool": int(temp > 24.0), "pump": 0, "fanWhy": why}

    def status(self) -> dict:
        elapsed = max(0.0, self._clock() - self._start)
        index = int(elapsed // CYCLE_S)
        age = elapsed - index * CYCLE_S
        seq = index + 1
        return build_status(self.row(index), seq=seq, age_s=age,
                            uptime_s=int(seq * CYCLE_S + age), boot_count=1,
                            source="mock-synthetic")


__all__ = ["ReplayFeed", "SyntheticFeed", "load_fyplog", "empty_status", "FYPLOG_SRC"]
