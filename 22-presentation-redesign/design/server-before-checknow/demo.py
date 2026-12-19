"""Demo mode: made-up readings and camera results, in memory only and always flagged as simulated."""
import math

from store import HISTORY_EVERY_S, Store
from validate import DEFAULT_SETPOINTS

BACKFILL_S = 24 * 3600
BACKFILL_STEP_S = 120


def reading(t: float) -> dict:
    """A board status message for time t. Smooth made-up values, not a model of the chamber."""
    def wave(middle, size, period):
        return round(middle + size * math.sin(2 * math.pi * t / period), 1)
    air, soil = wave(22, 1.2, 5400), wave(66, 4, 14400)
    humidity, co2 = wave(87.5, 2, 3600), round(wave(820, 90, 2700))
    probes = {"t1": air - 0.2, "t2": air + 0.2, "tavg": air, "airT": air, "soil1": soil, "soil2": soil, "soil": soil}
    return {
        "schema": "fyp-sensor-status/1", "source": "mock-synthetic",
        "device": {"uptime_s": int(t) % 86400, "boot_count": None, "reset_reason": None, "heap_free": None,
                   "fw": "demo"},
        "net": {"mode": "STA", "rssi_dbm": None},
        "sample": {"seq": int(t) % 2**31, "age_s": 0, "stale": False, "time": None},
        "sensors": {**{k: round(v, 1) for k, v in probes.items()}, "rh": humidity, "co2": co2, "co2warm": False},
        "sensor_err": [],
        "control": {"mode": "AUTO", "fan": False, "hum": humidity < 86, "cool": False, "pump": False,
                    "pump_blocked": False, "fanWhy": "-", "temp_ctrl": air, "temp_src": "airT"},
        "alerts": [],
    }


class Demo:
    def __init__(self, real: Store, clock, bay_count: int):
        self.real, self.clock, self.bay_count = real, clock, bay_count
        self.store = Store(":memory:", clock=clock)
        now = clock()
        with self.store.lock, self.store.db:
            for t in range(int(now - BACKFILL_S), int(now) - HISTORY_EVERY_S, BACKFILL_STEP_S):
                self.store._record(t, reading(t))

    def tick(self) -> None:
        status = reading(self.clock())
        self.store.sync("demo0000", {"status": status, "setpoints": dict(DEFAULT_SETPOINTS), "manual_left_s": 0,
                                     "remote": False, "acks": []}, deliver=False)
        saved = self.real.schedule(self.bay_count)
        for bay in range(1, self.bay_count + 1):
            last = self.store.bay_result(bay)
            due = (last and saved["enabled"] and bay in saved["selected_bays"]
                   and self.clock() - last["t"] >= saved["interval_hours"] * 3600)
            if not last or due:
                self.store.add_mold({"verdict": "NORMAL", "detector": "demo", "score": None, "threshold": None,
                                     "camera": None, "note": "Simulated: no camera looked at anything.",
                                     "bay": bay, "simulated": True})
