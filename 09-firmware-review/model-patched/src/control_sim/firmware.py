"""Actuator control, serial command parser and setup()/loop() of automatic_control_code.ino.

PATCHED COPY of 08-control-sim (never edit the original). Each proposal in
09-firmware-review/proposals/*.diff is mirrored here behind a flag in `Patches`.
With `Patches.none()` this behaves exactly like the original model.

Behavioural model written from a read of the source text only. Nothing from the
.ino is compiled or run. Comments cite .ino line numbers (file as found in
00-inbox-raw/.../sensorcode/automatic_control_code/automatic_control_code.ino, 520 lines).
"""
import math
from dataclasses import dataclass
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
PUMP_MAX_NO_RISE = 2  # proposal 08
SOIL_MIN_RISE_PCT = 3  # proposal 08
PUMP_MANUAL_GAP_MS = 60000  # proposal 11
COOLER_MIN_ON_MS = 180000
COOLER_MIN_OFF_MS = 180000
FAN_HUM_MIN_SWITCH_MS = 30000
CONTROL_INTERVAL_MS = 1000
SUMMARY_INTERVAL_MS = 5000  # line 471
SERIAL_BUF_SIZE = 8  # line 442: char buf[8] -> at most 7 characters kept

MANUAL_TIMEOUT_MS = 900000  # proposal 01: 15 min without a command -> back to AUTO
CMD_LINE_TIMEOUT_MS = 1000  # proposal 05: half-received line older than this is dropped

GpioWrite = Callable[[int, int, int], None]  # (pin, level, board_millis)


@dataclass(frozen=True)
class Patches:
    """One flag per proposal diff. All False = the original firmware behaviour."""

    manual: bool = False  # 01 explicit M, unknown lines never change mode, 15 min timeout, cooler cutoff in MANUAL
    pump: bool = False  # 02 boot counts as a pulse (lockout applies from boot)
    err_warn: bool = False  # 03 WARN line when an input is not used (actuation unchanged)
    cooler: bool = False  # 04 min-OFF counts from boot
    stale: bool = False  # 05 drop half-received noise after 1 s
    nul: bool = False  # 06 reject lines with NUL / control / non-ASCII bytes
    trunc: bool = False  # 07 reject lines longer than 7 characters
    soil_cap: bool = False  # 08 block AUTO pump when pulses do not raise the soil value
    warm_on: bool = False  # 09 during CO2 warm-up the reading may switch the fans ON (never hold them)
    manual_min: bool = False  # 10 manual C1 respects the cooler min-OFF; C0 always forces OFF; C1F forces ON (bench)
    manual_pump: bool = False  # 11 manual pulses at least 60 s apart
    wrap: bool = False  # 12 CO2 warm-up flag latched (millis() wrap)

    @classmethod
    def none(cls) -> "Patches":
        return cls()

    @classmethod
    def all(cls) -> "Patches":
        return cls(**{f: True for f in cls.__dataclass_fields__})


# Tests flip this default; the original model had no flags (equivalent to Patches.none()).
DEFAULT_PATCHES = Patches.all()


class Firmware:
    """One power-on session. A reset is modelled by creating a new instance (RAM state lost)."""

    def __init__(self, env: Environment, gpio: Optional[GpioWrite] = None, patches: Optional[Patches] = None):
        self.env = env
        self.patches = patches if patches is not None else DEFAULT_PATCHES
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
        self._manual_since = 0  # proposal 01
        self._last_rx = 0  # proposal 05
        self._bad = False  # proposals 06/07
        self._unused_prev = 0xFF  # proposal 03
        self._no_rise, self._soil_at_pulse, self._block_warned = 0, -1, False  # proposal 08
        self._manual_pump_at = None  # proposal 11
        self._last_summary = 0
        self.co2.latch_warmup = self.patches.wrap  # proposal 12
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
        if self.patches.cooler:  # proposal 04: min-OFF counts from boot
            self._cool_changed = now
        if self.patches.pump:  # proposal 02: boot counts as a pulse
            self._pump_last_pulse, self._pump_ever_run = now, True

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
            if not self.patches.manual:
                return
            if u32(now - self._manual_since) >= MANUAL_TIMEOUT_MS:  # proposal 01
                self.manual_mode = False
                self._print("MODE,AUTO,reason=manual-timeout")
            else:
                if not self.dht.sensor_ok and not self.ds.sensor_ok:  # cooler cutoff stays active in MANUAL
                    self.set_cool(False, now, True)
                return
        if u32(now - self._ctrl_last) < CONTROL_INTERVAL_MS:
            return
        self._ctrl_last = now

        # fans (lines 415-421)
        co2_valid = self.co2.sensor_ok and not self.co2.warming_up
        rh_valid = self.dht.sensor_ok
        rh = self.dht.air_rh
        co2_high = co2_valid and (self.co2.ppm >= CO2_FAN_OFF_PPM if self.fan_on else self.co2.ppm > CO2_FAN_ON_PPM)
        if self.patches.warm_on and self.co2.sensor_ok and self.co2.warming_up and self.co2.ppm > CO2_FAN_ON_PPM:
            co2_high = True  # proposal 09: preheat reading may start the fans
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
        if self.patches.soil_cap and self.soil.sensor_ok and self.soil.moisture_pct >= SOIL_PUMP_ON_PCT:
            self._no_rise, self._soil_at_pulse, self._block_warned = 0, -1, False
        if (not self.pump_on and self.soil.sensor_ok and self.soil.moisture_pct < SOIL_PUMP_ON_PCT
                and (not self._pump_ever_run or u32(now - self._pump_last_pulse) >= PUMP_LOCKOUT_MS)):
            if not self.patches.soil_cap:
                self.start_pump(now)
            else:  # proposal 08
                pct = self.soil.moisture_pct
                no_rise = self._soil_at_pulse >= 0 and pct < self._soil_at_pulse + SOIL_MIN_RISE_PCT
                if no_rise and self._no_rise >= PUMP_MAX_NO_RISE:
                    if not self._block_warned:
                        self._block_warned = True
                        self._print("WARN,pump_blocked=soil_not_rising")
                else:
                    self._no_rise = self._no_rise + 1 if no_rise else 0
                    self._soil_at_pulse = pct
                    self.start_pump(now)

        if self.patches.err_warn:  # proposal 03: report unused inputs, actuation unchanged
            unused = ((0 if co2_valid else 1) | (0 if rh_valid else 2)
                      | (0 if self.ds.sensor_ok else 4) | (0 if self.soil.sensor_ok else 8))
            if unused != self._unused_prev:
                self._unused_prev = unused
                if not unused:
                    self._print("INFO,all_inputs_used")
                else:
                    names = [n for bit, n in ((1, "CO2 "), (2, "RH "), (4, "DS18B20 "), (8, "SOIL ")) if unused & bit]
                    self._print("WARN,unused_inputs=" + "".join(names))

    # ------------------------------------------------------------------ serial (lines 441-465)
    def serial_write(self, data: bytes) -> None:
        """Bytes typed into / received on the Serial Monitor."""
        self._rx.extend(data)

    def serial_commands(self) -> None:
        while self._rx:
            c = self._rx.pop(0)
            if self.patches.stale:  # proposal 05
                rx = self.ms
                if self._cmd_buf and u32(rx - self._last_rx) > CMD_LINE_TIMEOUT_MS:
                    self._cmd_buf.clear()
                    self._bad = False
                self._last_rx = rx
            if c not in (0x0A, 0x0D):  # line 445
                if self.patches.nul and (c < 0x20 or c > 0x7E):  # proposal 06
                    self._bad = True
                if len(self._cmd_buf) < SERIAL_BUF_SIZE - 1:
                    self._cmd_buf.append(toupper(c))  # silently drops chars beyond 7
                elif self.patches.trunc:  # proposal 07
                    self._bad = True
                continue
            if not self._cmd_buf:
                continue
            buf = to_cstr(bytes(self._cmd_buf))  # C string: ends at first NUL
            self._cmd_buf.clear()
            if self._bad:
                self._bad = False
                self._print("CMD,rejected")
                continue
            self._dispatch(buf, self.ms)

    def _manual_pump_ok(self, now: int) -> bool:  # proposal 11
        if not self.patches.manual_pump:
            return True
        if self._manual_pump_at is not None and u32(now - self._manual_pump_at) < PUMP_MANUAL_GAP_MS:
            self._print("CMD,refused=pump gap 60 s")
            return False
        self._manual_pump_at = now
        return True

    def _dispatch(self, buf: bytes, now: int) -> None:
        text = buf.decode("latin-1")
        if buf == b"A":  # line 449
            self.manual_mode = False
            self._print("MODE,AUTO")
            return
        if self.patches.manual:  # proposal 01
            if buf == b"M":
                self.manual_mode, self._manual_since = True, now
                self._print("MODE,MANUAL")
                return
            if not self.manual_mode:
                self._print("CMD,ignored=%s (send M first)" % text)
                return
        else:
            self.manual_mode = True  # line 450: ANY other line, valid or not, enters MANUAL
        if buf == b"F1":
            self.set_fan(True, now, True)
        elif buf == b"F0":
            self.set_fan(False, now, True)
        elif buf == b"H1":
            self.set_hum(True, now, True)
        elif buf == b"H0":
            self.set_hum(False, now, True)
        elif buf == b"C0":
            self.set_cool(False, now, True)  # proposal 10: an OFF request is never refused by a timer
        elif buf == b"C1":
            if self.patches.manual_min:  # proposal 10: C1 respects the min-OFF time
                self.set_cool(True, now)
                if not self.cool_on:
                    self._print("CMD,refused=cooler min time (C1F forces)")
                    return
            else:
                self.set_cool(True, now, True)
        elif self.patches.manual_min and buf == b"C1F":
            self.set_cool(True, now, True)  # bench only
        elif buf == b"P":
            if not self.pump_on:
                if not self._manual_pump_ok(now):
                    return
                self.start_pump(now)
        elif buf == b"P0":
            self.pump_on = False
            self._relay_write(RELAY_PUMP_PIN, False)
        elif buf[:1] == b"P" and 1 <= atoi(buf[1:]) <= 30:  # lines 459-461
            if not self.pump_on:
                if not self._manual_pump_ok(now):
                    return
                self.start_pump(now, atoi(buf[1:]) * 1000)
        else:
            # line 462: reports "unknown" but manualMode was already set on line 450
            self._print("CMD,unknown=%s" % text)
            return
        self._manual_since = now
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
