"""Actuator control, serial command parser and setup()/loop() of automatic_control_code.ino.

Behavioural model written from a read of the source text only. Nothing from the
.ino is compiled or run. Comments cite .ino line numbers (file as found in
00-inbox-raw/.../sensorcode/automatic_control_code/automatic_control_code.ino, 520 lines).
"""
import math
from typing import Callable, List, Optional, Tuple

from .cstr import atoi, to_cstr, toupper
from .env import Environment
from .sensors import Co2, Dht22, Ds18b20, Soil, u32

# ---- relay pins and polarity (lines 333-338)
RELAY_HUMIDIFIER_PIN = 18
RELAY_FANS_PIN = 19
RELAY_PUMP_PIN = 23
RELAY_COOLER_PIN = 25
RELAY_ACTIVE_LOW = False

# ---- CONTROL SETTINGS (lines 341-355)
CO2_FAN_ON_PPM = 1000
CO2_FAN_OFF_PPM = 800
RH_FAN_ON_PCT = 95.0
RH_FAN_OFF_PCT = 90.0
RH_HUM_ON_PCT = 85.0
RH_HUM_OFF_PCT = 90.0
T_COOL_ON_C = 24.0
T_COOL_OFF_C = 21.0
SOIL_PUMP_ON_PCT = 60
PUMP_PULSE_MS = 5000
PUMP_LOCKOUT_MS = 600000
COOLER_MIN_ON_MS = 180000
COOLER_MIN_OFF_MS = 180000
FAN_HUM_MIN_SWITCH_MS = 30000
CONTROL_INTERVAL_MS = 1000
SUMMARY_INTERVAL_MS = 5000  # line 471
SERIAL_BUF_SIZE = 8  # line 442: char buf[8] -> at most 7 characters kept

GpioWrite = Callable[[int, int, int], None]  # (pin, level, board_millis)


class Firmware:
    """One power-on session. A reset is modelled by creating a new instance (RAM state lost)."""

    def __init__(self, env: Environment, gpio: Optional[GpioWrite] = None):
        self.env = env
        self._gpio = gpio or (lambda pin, level, ms: None)
        self.ms = 0  # millis()
        self.serial_out: List[Tuple[int, str]] = []
        self._rx = bytearray()  # Serial RX buffer
        # sensor modules
        self.ds, self.dht, self.soil, self.co2 = Ds18b20(env), Dht22(env), Soil(env), Co2(env)
        # actuator state (lines 358-366)
        self.fan_on = self.hum_on = self.cool_on = self.pump_on = False
        self.manual_mode = False
        self.fan_reason = "-"
        self.control_temp_c = math.nan
        self._ctrl_last = self._fan_changed = self._hum_changed = self._cool_changed = 0
        self._pump_start = self._pump_last_pulse = 0
        self._pump_pulse_ms = 5000
        self._pump_ever_run = False  # RAM only: lost on every reset (line 366)
        self._cmd_buf = bytearray()  # static char buf[8] / len (line 442)
        self._last_summary = 0
        self._setup()

    # ------------------------------------------------------------------ helpers
    def _print(self, line: str) -> None:
        self.serial_out.append((self.ms, line))

    def _relay_write(self, pin: int, on: bool) -> None:  # lines 368-370
        self._gpio(pin, 1 if (on ^ RELAY_ACTIVE_LOW) else 0, self.ms)

    # ------------------------------------------------------------------ setup (lines 478-490)
    def _ctrl_begin(self) -> None:  # lines 372-382
        for pin in (RELAY_HUMIDIFIER_PIN, RELAY_FANS_PIN, RELAY_PUMP_PIN, RELAY_COOLER_PIN):
            self._relay_write(pin, False)  # OFF level first
            self._relay_write(pin, False)
        now = self.ms
        self._fan_changed = self._hum_changed = u32(now - FAN_HUM_MIN_SWITCH_MS)
        # Line 382: the 3-min min-OFF timer starts "already expired" -> cooler may start at once.
        self._cool_changed = u32(now - COOLER_MIN_OFF_MS)

    def _setup(self) -> None:
        self._ctrl_begin()  # line 479, millis() is about 0
        self.ms += 500  # line 481: delay(500)
        self._print("")
        self._print("=== FYP sensor board: automatic control ===")
        self.ds.begin(self.ms)
        self.dht.begin(self.ms)
        self.co2.begin(self.ms)
        self._print("DS18B20 probes found: %d (expected 2)" % self.ds.probe_count)
        self._print("CO2 warming up for 3 min: fans ignore CO2 until then")

    # ------------------------------------------------------------------ setters (lines 384-404)
    def set_fan(self, on: bool, now: int, force: bool = False) -> None:
        if on == self.fan_on:
            return
        if not force and u32(now - self._fan_changed) < FAN_HUM_MIN_SWITCH_MS:
            return
        self.fan_on, self._fan_changed = on, now
        self._relay_write(RELAY_FANS_PIN, on)

    def set_hum(self, on: bool, now: int, force: bool = False) -> None:
        if on == self.hum_on:
            return
        if not force and u32(now - self._hum_changed) < FAN_HUM_MIN_SWITCH_MS:
            return
        self.hum_on, self._hum_changed = on, now
        self._relay_write(RELAY_HUMIDIFIER_PIN, on)

    def set_cool(self, on: bool, now: int, force: bool = False) -> None:
        if on == self.cool_on:
            return
        min_time = COOLER_MIN_ON_MS if self.cool_on else COOLER_MIN_OFF_MS  # line 396
        if not force and u32(now - self._cool_changed) < min_time:
            return
        self.cool_on, self._cool_changed = on, now
        self._relay_write(RELAY_COOLER_PIN, on)

    def start_pump(self, now: int, ms: int = PUMP_PULSE_MS) -> None:  # lines 400-404
        self._pump_pulse_ms = ms
        self.pump_on, self._pump_start, self._pump_last_pulse = True, now, now
        self._pump_ever_run = True
        self._relay_write(RELAY_PUMP_PIN, True)

    # ------------------------------------------------------------------ control (lines 407-438)
    def ctrl_update(self) -> None:
        now = self.ms
        # Line 409: the pump pulse is timed even in MANUAL mode.
        if self.pump_on and u32(now - self._pump_start) >= self._pump_pulse_ms:
            self.pump_on = False
            self._relay_write(RELAY_PUMP_PIN, False)
        if self.manual_mode:  # line 410: MANUAL skips every rule below (ERR cutoff, min times)
            return
        if u32(now - self._ctrl_last) < CONTROL_INTERVAL_MS:
            return
        self._ctrl_last = now

        # fans (lines 415-421)
        co2_valid = self.co2.sensor_ok and not self.co2.warming_up
        rh_valid = self.dht.sensor_ok
        rh = self.dht.air_rh
        co2_high = co2_valid and (self.co2.ppm >= CO2_FAN_OFF_PPM if self.fan_on else self.co2.ppm > CO2_FAN_ON_PPM)
        rh_high = rh_valid and (rh >= RH_FAN_OFF_PCT if self.fan_on else rh > RH_FAN_ON_PCT)
        want_fan = co2_high or rh_high
        self.fan_reason = ("CO2+RH" if rh_high else "CO2") if co2_high else ("RH" if rh_high else "-")
        # Line 421: forced OFF only when BOTH redundant inputs are lost.
        self.set_fan(want_fan, now, (not co2_valid) and (not rh_valid))

        # humidifier (lines 424-426): single sensor (DHT22), cut off when it is lost
        if not rh_valid:
            self.set_hum(False, now, True)
        elif not self.hum_on and rh < RH_HUM_ON_PCT:
            self.set_hum(True, now)
        elif self.hum_on and rh >= RH_HUM_OFF_PCT:
            self.set_hum(False, now)

        # cooler (lines 429-432): DHT22 first, DS18B20 average as backup
        if self.dht.sensor_ok:
            self.control_temp_c = self.dht.air_t
        else:
            self.control_temp_c = self.ds.container_c if self.ds.sensor_ok else math.nan
        t = self.control_temp_c
        if math.isnan(t):  # line 430: forced OFF only when BOTH temperature sources are lost
            self.set_cool(False, now, True)
        elif not self.cool_on and t > T_COOL_ON_C:
            self.set_cool(True, now)
        elif self.cool_on and t <= T_COOL_OFF_C:
            self.set_cool(False, now)

        # pump (lines 435-437)
        if (not self.pump_on and self.soil.sensor_ok and self.soil.moisture_pct < SOIL_PUMP_ON_PCT
                and (not self._pump_ever_run or u32(now - self._pump_last_pulse) >= PUMP_LOCKOUT_MS)):
            self.start_pump(now)

    # ------------------------------------------------------------------ serial (lines 441-465)
    def serial_write(self, data: bytes) -> None:
        """Bytes typed into / received on the Serial Monitor."""
        self._rx.extend(data)

    def serial_commands(self) -> None:
        while self._rx:
            c = self._rx.pop(0)
            if c not in (0x0A, 0x0D):  # line 445
                if len(self._cmd_buf) < SERIAL_BUF_SIZE - 1:
                    self._cmd_buf.append(toupper(c))  # silently drops chars beyond 7
                continue
            if not self._cmd_buf:
                continue
            buf = to_cstr(bytes(self._cmd_buf))  # C string: ends at first NUL
            self._cmd_buf.clear()
            self._dispatch(buf, self.ms)

    def _dispatch(self, buf: bytes, now: int) -> None:
        text = buf.decode("latin-1")
        if buf == b"A":  # line 449
            self.manual_mode = False
            self._print("MODE,AUTO")
            return
        self.manual_mode = True  # line 450: ANY other line, valid or not, enters MANUAL
        if buf == b"F1":
            self.set_fan(True, now, True)
        elif buf == b"F0":
            self.set_fan(False, now, True)
        elif buf == b"H1":
            self.set_hum(True, now, True)
        elif buf == b"H0":
            self.set_hum(False, now, True)
        elif buf == b"C1":
            self.set_cool(True, now, True)
        elif buf == b"C0":
            self.set_cool(False, now, True)
        elif buf == b"P":
            if not self.pump_on:
                self.start_pump(now)
        elif buf == b"P0":
            self.pump_on = False
            self._relay_write(RELAY_PUMP_PIN, False)
        elif buf[:1] == b"P" and 1 <= atoi(buf[1:]) <= 30:  # lines 459-461
            if not self.pump_on:
                self.start_pump(now, atoi(buf[1:]) * 1000)
        else:
            # line 462: reports "unknown" but manualMode was already set on line 450
            self._print("CMD,unknown=%s" % text)
            return
        self._print("MODE,MANUAL,cmd=%s" % text)

    # ------------------------------------------------------------------ loop (lines 492-520)
    @staticmethod
    def _fmt_temp(key: str, v: float) -> str:
        return "%s=ERR," % key if math.isnan(v) else "%s=%.2f," % (key, v)

    def _summary(self) -> None:
        s = "ALL," + self._fmt_temp("t1", self.ds.probe_c[0]) + self._fmt_temp("t2", self.ds.probe_c[1])
        s += self._fmt_temp("tavg", self.ds.container_c)
        if self.dht.sensor_ok:
            s += "airT=%.1f,rh=%.1f," % (self.dht.air_t, self.dht.air_rh)
        else:
            s += "airT=ERR,rh=ERR,"
        for p in range(2):
            pct = self.soil.probe_pct[p]
            s += "soil%d=ERR," % (p + 1) if pct < 0 else "soil%d=%d," % (p + 1, pct)
        s += "soil=%d," % self.soil.moisture_pct if self.soil.sensor_ok else "soil=ERR,"
        s += "co2=%d," % self.co2.ppm if self.co2.sensor_ok else "co2=ERR,"
        s += "co2warm=%d" % (1 if self.co2.warming_up else 0)
        self._print(s)
        self._print("CTRL,mode=%s,fan=%d,hum=%d,cool=%d,pump=%d,fanWhy=%s" % (
            "MANUAL" if self.manual_mode else "AUTO", self.fan_on, self.hum_on, self.cool_on,
            self.pump_on, self.fan_reason))

    def loop(self) -> None:
        now = self.ms
        self.ds.update(now)
        self.dht.update(now)
        self.soil.update(now)
        self.co2.update(now)
        self.serial_commands()
        self.ctrl_update()
        if u32(now - self._last_summary) < SUMMARY_INTERVAL_MS:
            return
        self._last_summary = now
        self._summary()

    def run(self, duration_ms: int, dt_ms: int = 10) -> None:
        """Advance simulated time; loop() runs once per dt (a real loop() spins far faster)."""
        end = self.ms + duration_ms
        while self.ms < end:
            self.loop()
            self.ms += dt_ms
