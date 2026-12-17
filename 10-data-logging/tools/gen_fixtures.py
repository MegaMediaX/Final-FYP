"""Generate the synthetic fixture logs (deterministic, no board, no randomness).

Usage:  .venv/bin/python tools/gen_fixtures.py
Writes tests/fixtures/*.log and sample/session_demo.log. Line format copied from the firmware
print code (read only); the physics here is a toy model that only has to respect the control
thresholds, it does not describe the real chamber.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
import synth  # noqa: E402

FIX = ROOT / "tests" / "fixtures"


def good_auto(ticks=1440):
    """2 h of AUTO operation obeying the firmware thresholds (5 s per tick)."""
    T, rh, co2, soil = 22.5, 88.0, 600.0, 75.0
    fan = hum = cool = 0
    fan_t = hum_t = cool_t = -999
    last_pulse = -999
    pump = 0
    why = "-"
    out = synth.boot()
    for k in range(ticks):
        warm = 1 if k < 36 else 0
        c = int(co2)
        co2_high = (not warm) and (c >= 800 if fan else c > 1000)
        rh_high = rh >= 90 if fan else rh > 95
        want_fan = int(co2_high or rh_high)
        why = "CO2" if co2_high else ("RH" if rh_high else "-")
        if want_fan != fan and k - fan_t >= 6:
            fan, fan_t = want_fan, k
        if not hum and rh < 85 and k - hum_t >= 6:
            hum, hum_t = 1, k
        elif hum and rh >= 90 and k - hum_t >= 6:
            hum, hum_t = 0, k
        if not cool and T > 24.0 and k - cool_t >= 36:
            cool, cool_t = 1, k
        elif cool and T <= 21.0 and k - cool_t >= 36:
            cool, cool_t = 0, k
        pump = 0
        shown = int(soil)               # the board prints the reading that triggered the pulse
        if int(soil) < 60 and k - last_pulse >= 120:
            pump, last_pulse, soil = 1, k, soil + 8
        s1, s2 = shown - 1, shown + 1
        out += synth.pair(t1=round(T - 0.2, 2), t2=round(T + 0.15, 2), airT=round(T, 1),
                          rh=round(rh, 1), soil1=s1, soil2=s2, co2=int(co2), co2warm=warm,
                          mode="AUTO", fan=fan, hum=hum, cool=cool, pump=pump, fanWhy=why)
        T += -0.02 if cool else 0.006
        rh += (0.15 if hum else -0.03) - (0.1 if fan else 0)
        co2 += 0.6 - (4.0 if fan else 0)
        soil -= 0.02
    return out


def pump_reset_risk():
    out = []
    for _ in range(2):
        out += synth.boot()
        out += synth.pair(soil1=40, soil2=40, pump=1)       # pulse at first read after reset
        for _ in range(20):
            out += synth.pair(soil1=40, soil2=40)
    return out


def cooler_reboot_risk():
    out = []
    for _ in range(3):
        out += synth.boot()
        for _ in range(8):
            out += synth.pair(airT=26.0, t1=26.0, t2=26.0, cool=1)
    return out


def manual_commands():
    out = synth.boot() + synth.pair() * 3
    out += [synth.cmd("F1")] + synth.pair(mode="MANUAL", fan=1) + [synth.cmd("F0")] + synth.pair(mode="MANUAL")
    out += [synth.cmd("H1")] + synth.pair(mode="MANUAL", hum=1) + [synth.cmd("H0")] + synth.pair(mode="MANUAL")
    out += [synth.cmd("P")] + synth.pair(mode="MANUAL", pump=1) + synth.pair(mode="MANUAL")
    out += ["CMD,unknown=XYZ"] + synth.pair(mode="MANUAL") + [synth.cmd("A", manual=False)] + synth.pair()
    return out


def sensor_err_noise():
    noise = ["ets Jun  8 2016 00:22:57", "rst:0x1 (POWERON_RESET),boot:0x13 (SPI_FAST_FLASH_BOOT)",
             "configsip: 0, SPIWP:0xee", "\x1b[0;32mI (31) boot: ESP-IDF v4.4.1\x1b[0m"]
    body = synth.boot() + synth.pair(co2warm=1, co2=None) + synth.pair(airT=None, rh=None, co2=480)
    body += synth.pair(airT=None, rh=None, t1=None, t2=None)
    body += [synth.all_line()[:40]] + [synth.ctrl_line()[:25]] + synth.pair(co2=None) + [""]
    body += synth.pair(soil1=None, soil2=None)
    lines, sec = list(noise), 0
    for ln in body:
        stamp = f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}.{(sec * 37) % 1000:03d} -> "
        lines.append(stamp + ln if ln[:4] in ("ALL,", "CTRL") else ln)
        sec += 5 if ln.startswith("CTRL") else 0
    return lines


def main():
    FIX.mkdir(parents=True, exist_ok=True)
    (ROOT / "sample").mkdir(exist_ok=True)
    gen = {"good_auto_2h.log": good_auto, "pump_reset_risk.log": pump_reset_risk,
           "cooler_reboot_risk.log": cooler_reboot_risk, "manual_commands.log": manual_commands,
           "sensor_err_noise.log": sensor_err_noise}
    for name, fn in gen.items():
        (FIX / name).write_text("\n".join(fn()) + "\n", encoding="utf-8")
    (ROOT / "sample" / "session_demo.log").write_text((FIX / "good_auto_2h.log").read_text(), encoding="utf-8")
    print("fixtures written to", FIX)


if __name__ == "__main__":
    main()
