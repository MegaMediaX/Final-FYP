"""Synthetic serial-line builders. Format copied from automatic_control_code.ino print code (read only)."""

SENSOR_KEYS = {"t1", "t2", "tavg", "airT", "rh", "soil1", "soil2", "soil", "co2", "co2warm"}
BOOT_BANNER = "=== FYP sensor board: automatic control ==="


def _f(v, spec):
    return "ERR" if v is None else format(v, spec)


def all_line(t1=20.0, t2=20.2, tavg="auto", airT=20.1, rh=87.0, soil1=70, soil2=72,
             soil="auto", co2=700, co2warm=0):
    if tavg == "auto":
        tavg = None if t1 is None or t2 is None else (t1 + t2) / 2
    if soil == "auto":
        soil = None if soil1 is None or soil2 is None else (soil1 + soil2) // 2
    return (f"ALL,t1={_f(t1, '.2f')},t2={_f(t2, '.2f')},tavg={_f(tavg, '.2f')},"
            f"airT={_f(airT, '.1f')},rh={_f(rh, '.1f')},soil1={_f(soil1, 'd')},"
            f"soil2={_f(soil2, 'd')},soil={_f(soil, 'd')},co2={_f(co2, 'd')},co2warm={co2warm}")


def ctrl_line(mode="AUTO", fan=0, hum=0, cool=0, pump=0, fanWhy="-"):
    return f"CTRL,mode={mode},fan={fan},hum={hum},cool={cool},pump={pump},fanWhy={fanWhy}"


def pair(**kw):
    """One 5 s cycle: ALL line + CTRL line. Sensor keys go to ALL, the rest to CTRL."""
    s = {k: v for k, v in kw.items() if k in SENSOR_KEYS}
    c = {k: v for k, v in kw.items() if k not in SENSOR_KEYS}
    return [all_line(**s), ctrl_line(**c)]


def cmd(text, manual=True):
    return f"MODE,MANUAL,cmd={text}" if manual else f"MODE,{text}"


def boot():
    return ["", BOOT_BANNER, "DS18B20 probes found: 2 (expected 2)",
            "CO2 warming up for 3 min: fans ignore CO2 until then"]
