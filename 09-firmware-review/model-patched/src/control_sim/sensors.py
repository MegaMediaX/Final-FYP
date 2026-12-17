"""Sensor modules of automatic_control_code.ino (lines 47-329), modelled at their real cadence.

Every method mirrors the .ino function named in its docstring. Time is the board's
millis() as an unsigned 32-bit value (wrap-around is kept on purpose, see u32).
"""
import math
from typing import List

from .env import Environment

NAN = math.nan


def u32(x: int) -> int:
    """uint32_t arithmetic (millis() subtraction in the .ino wraps)."""
    return x & 0xFFFFFFFF


# ------------------------------ DS18B20 (lines 47-121) -----------------------------
DS_READ_INTERVAL_MS = 5000  # line 53
DS_CONVERT_TIME_MS = 800  # line 54
DS_RESCAN_MS = 10000  # line 55
DS_MAX_PROBES = 4  # line 51


class Ds18b20:
    def __init__(self, env: Environment):
        self.env = env
        self.container_c = NAN  # line 58
        self.probe_c: List[float] = [NAN] * DS_MAX_PROBES  # line 59
        self.probe_count = 0  # line 60
        self.valid_count = 0  # line 61
        self.sensor_ok = False  # line 62
        self._idx: List[int] = []  # bus position of each found probe (dsAddr, line 67)
        self._converting = False  # dsState, line 69
        self._last = 0  # dsLastTime, line 70

    def _scan(self) -> None:  # dsScan, lines 72-80
        present = [i for i, t in enumerate(self.env.ds_temps) if t is not None]
        self._idx = present[:DS_MAX_PROBES]
        self.probe_count = len(self._idx)

    def begin(self, now: int) -> None:  # dsBegin, lines 82-85
        self._scan()
        self._last = u32(now - DS_READ_INTERVAL_MS)  # first reading starts at once

    def update(self, now: int) -> bool:  # dsUpdate, lines 88-120
        if self.probe_count == 0:  # line 91
            if u32(now - self._last) >= DS_RESCAN_MS:
                self._last = now
                self._scan()
            self.container_c = NAN
            self.valid_count = 0
            self.sensor_ok = False
            return False
        if not self._converting:  # line 97
            if u32(now - self._last) < DS_READ_INTERVAL_MS:
                return False
            self._last = now
            self._converting = True
            return False
        if u32(now - self._last) < DS_CONVERT_TIME_MS:  # line 105
            return False
        self._converting = False
        total, self.valid_count = 0.0, 0
        for i in range(self.probe_count):  # lines 109-115
            raw = self.env.ds_temps[self._idx[i]]
            t = -127.0 if raw is None else raw  # DEVICE_DISCONNECTED_C
            valid = t != -127.0 and t != 85.0 and -55 < t < 125  # line 112
            self.probe_c[i] = t if valid else NAN
            if valid:
                total += t
                self.valid_count += 1
        self.container_c = total / self.valid_count if self.valid_count else NAN  # line 116
        self.sensor_ok = self.valid_count > 0
        if not self.sensor_ok:
            self.probe_count = 0  # line 118: force a re-scan
        return True


# -------------------------------- DHT22 (lines 123-170) ----------------------------
DHT_READ_INTERVAL_MS = 5000  # line 127
DHT_MAX_FAILS = 3  # line 128


class Dht22:
    def __init__(self, env: Environment):
        self.env = env
        self.air_t = NAN  # line 131
        self.air_rh = NAN  # line 132
        self.sensor_ok = False  # line 133
        self._last = 0
        self._first = True  # dhtFirstRead, line 138
        self._fails = 0  # line 139

    def begin(self, now: int) -> None:  # lines 141-144
        self._last = now

    def update(self, now: int) -> bool:  # lines 147-169
        wait = 2000 if self._first else DHT_READ_INTERVAL_MS
        if u32(now - self._last) < wait:
            return False
        self._last = now
        self._first = False
        if self.env.dht is None:
            h = t = NAN
        else:
            h, t = self.env.dht
        valid = not math.isnan(h) and not math.isnan(t) and 0 <= h <= 100 and -40 < t < 80  # line 157
        if valid:
            self.air_t, self.air_rh = t, h
            self._fails = 0
            self.sensor_ok = True
        else:
            self._fails += 1
            if self._fails >= DHT_MAX_FAILS:  # line 163: ERR only after 3 failed reads (~15 s)
                self.air_t = self.air_rh = NAN
                self.sensor_ok = False
        return True


# ------------------------------- Soil (lines 172-247) ------------------------------
SOIL_READ_INTERVAL_MS = 60000  # line 179
SOIL_SETTLE_MS = 150  # line 180
SOIL_DRY_RAW = (4095, 4095)  # line 177
SOIL_WET_RAW = (1331, 1734)  # line 178
SOIL_FAULT_RAW = 50  # line 182


def soil_raw_to_percent(p: int, raw: int) -> int:  # lines 206-209
    num = (SOIL_DRY_RAW[p] - raw) * 100
    den = SOIL_DRY_RAW[p] - SOIL_WET_RAW[p]
    pct = int(num / den)  # C integer division truncates toward zero
    return max(0, min(100, pct))


class Soil:
    def __init__(self, env: Environment):
        self.env = env
        self.probe_pct = [-1, -1]  # line 186
        self.moisture_pct = -1  # line 187
        self.valid_count = 0
        self.sensor_ok = False  # line 189
        self._settling = False  # soilState, line 193
        self._last = 0
        self._power_on_at = 0
        self._first = True  # soilFirstRead, line 196

    def update(self, now: int) -> bool:  # lines 212-246
        if not self._settling:
            if self._first or u32(now - self._last) >= SOIL_READ_INTERVAL_MS:  # line 216
                self._power_on_at = now
                self._settling = True
            return False
        if u32(now - self._power_on_at) < SOIL_SETTLE_MS:  # line 225
            return False
        sum_pct, self.valid_count = 0, 0
        for p in range(2):
            raw = self.env.soil_raw[p]
            ok = raw >= SOIL_FAULT_RAW  # line 233
            self.probe_pct[p] = soil_raw_to_percent(p, raw) if ok else -1
            if ok:
                sum_pct += self.probe_pct[p]
                self.valid_count += 1
        self.sensor_ok = self.valid_count > 0
        self.moisture_pct = (sum_pct + self.valid_count // 2) // self.valid_count if self.sensor_ok else -1  # line 240
        self._last = now
        self._first = False
        self._settling = False
        return True


# -------------------------------- MH-Z14A CO2 (lines 249-329) ----------------------
CO2_READ_INTERVAL_MS = 5000  # line 254
CO2_REPLY_TIMEOUT_MS = 200  # line 255
CO2_WARMUP_MS = 180000  # line 256
CO2_MAX_FAILS = 3  # line 257


class Co2:
    def __init__(self, env: Environment):
        self.env = env
        self.ppm = -1  # line 261
        self.sensor_ok = False  # line 262
        self.warming_up = True  # line 263
        self.latch_warmup = False  # proposal 12: warm-up flag may only fall, never rise again
        self._waiting = False  # co2State, line 270
        self._last = 0
        self._start = 0
        self._fails = 0
        self._reply_ready = False  # reply bytes sit in the UART buffer

    def _fail(self) -> None:  # co2Fail, lines 283-285
        self._fails += 1
        if self._fails >= CO2_MAX_FAILS:
            self.ppm = -1
            self.sensor_ok = False

    def begin(self, now: int) -> None:  # lines 287-292
        self._start = now
        self._last = u32(now - CO2_READ_INTERVAL_MS + 1000)  # first request after 1 s

    def update(self, now: int) -> bool:  # lines 295-328
        if self.warming_up or not self.latch_warmup:
            self.warming_up = u32(now - self._start) < CO2_WARMUP_MS  # line 297
        if not self._waiting:
            if u32(now - self._last) < CO2_READ_INTERVAL_MS:
                return False
            self._reply_ready = self.env.co2 is not None  # sensor answers within ~10 ms
            self._last = now
            self._waiting = True
            return False
        if self._reply_ready:  # 9 valid bytes collected (lines 308-321)
            self._waiting = False
            ppm = self.env.co2
            if 0 <= ppm <= 10000:  # line 318
                self.ppm, self.sensor_ok, self._fails = ppm, True, 0
            else:
                self._fail()
            return True
        if u32(now - self._last) > CO2_REPLY_TIMEOUT_MS:  # line 323
            self._waiting = False
            self._fail()
            return True
        return False
