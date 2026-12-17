"""Build the GET /status JSON (schema fyp-sensor-status/1) from one ALL+CTRL row.

A row is a dict in the 10-data-logging table format (keys t1..co2warm, mode, fan, hum,
cool, pump, fanWhy). None means ERR. The input row is never changed. Stdlib only.
"""
from typing import Any, Optional

SCHEMA_ID = "fyp-sensor-status/1"
STALE_AFTER_S = 15.0           # 3 missed 5 s cycles
SENSOR_KEYS = ("t1", "t2", "tavg", "airT", "rh", "soil1", "soil2", "soil", "co2")
RELAY_KEYS = ("fan", "hum", "cool", "pump")
FAN_WHY = ("-", "CO2", "RH", "CO2+RH")
MODES = ("AUTO", "MANUAL")

# Display targets (overview.md: 18-25 C, RH 85-90 %, CO2 < 1000 ppm). Alerts only, no control.
T_MIN, T_MAX = 18.0, 25.0
RH_MIN, RH_MAX = 85.0, 90.0
CO2_MAX = 1000


def _flag(name: str, value: Any) -> bool:
    if value not in (0, 1, True, False):
        raise ValueError(f"{name} must be 0 or 1, got {value!r}")
    return bool(value)


def _control_temp(row: dict) -> tuple:
    if row.get("airT") is not None:
        return row["airT"], "airT"
    if row.get("tavg") is not None:
        return row["tavg"], "tavg"
    return None, None


def _alert(code: str, level: str) -> dict:
    return {"code": code, "level": level}


def _alerts(stale: bool, sensors: dict, control: dict, errs: list) -> list:
    out = []
    if stale:
        out.append(_alert("STALE", "alarm"))
    if control["mode"] == "MANUAL":
        out.append(_alert("MANUAL_MODE", "alarm"))
    if errs:
        out.append(_alert("SENSOR_ERR", "warn"))
    if sensors["co2warm"]:
        out.append(_alert("CO2_WARMUP", "info"))
    t = control["temp_ctrl"]
    if t is not None and t > T_MAX:
        out.append(_alert("T_HIGH", "warn"))
    if t is not None and t < T_MIN:
        out.append(_alert("T_LOW", "warn"))
    rh = sensors["rh"]
    if rh is not None and rh > RH_MAX:
        out.append(_alert("RH_HIGH", "info"))
    if rh is not None and rh < RH_MIN:
        out.append(_alert("RH_LOW", "info"))
    co2 = sensors["co2"]
    if co2 is not None and co2 > CO2_MAX and not sensors["co2warm"]:
        out.append(_alert("CO2_HIGH", "warn"))
    return out


def _envelope(*, seq: int, age_s: float, stale: bool, uptime_s: int, boot_count: Optional[int],
              source: str, net_mode: str, rssi_dbm: Optional[int], reset_reason: Optional[str],
              heap_free: Optional[int], fw: Optional[str], time: Optional[str]) -> dict:
    return {
        "schema": SCHEMA_ID,
        "source": source,
        "device": {"uptime_s": int(uptime_s), "boot_count": boot_count,
                   "reset_reason": reset_reason, "heap_free": heap_free, "fw": fw},
        "net": {"mode": net_mode, "rssi_dbm": rssi_dbm},
        "sample": {"seq": seq, "age_s": round(float(age_s), 1), "stale": stale, "time": time},
    }


def build_status(row: dict, *, seq: int, age_s: float, uptime_s: int,
                 boot_count: Optional[int] = None, source: str = "mock-replay",
                 net_mode: str = "STA", rssi_dbm: Optional[int] = None,
                 reset_reason: Optional[str] = None, heap_free: Optional[int] = None,
                 fw: Optional[str] = None, time: Optional[str] = None) -> dict:
    """Return a new status dict for one snapshot. Raises ValueError on a malformed row."""
    if seq < 1:
        raise ValueError("seq must be >= 1 for a real snapshot (use empty_status)")
    if age_s < 0:
        raise ValueError("age_s must be >= 0")
    if row.get("mode") not in MODES:
        raise ValueError(f"mode must be AUTO or MANUAL, got {row.get('mode')!r}")
    if row.get("fanWhy") not in FAN_WHY:
        raise ValueError(f"bad fanWhy {row.get('fanWhy')!r}")
    sensors = {k: row.get(k) for k in SENSOR_KEYS}
    sensors["co2warm"] = _flag("co2warm", row.get("co2warm"))
    temp_ctrl, temp_src = _control_temp(row)
    control = {"mode": row["mode"]}
    control.update({k: _flag(k, row.get(k)) for k in RELAY_KEYS})
    control.update({"fanWhy": row["fanWhy"], "temp_ctrl": temp_ctrl, "temp_src": temp_src})
    errs = [k for k in SENSOR_KEYS if sensors[k] is None]
    stale = age_s > STALE_AFTER_S
    status = _envelope(seq=seq, age_s=age_s, stale=stale, uptime_s=uptime_s,
                       boot_count=boot_count, source=source, net_mode=net_mode,
                       rssi_dbm=rssi_dbm, reset_reason=reset_reason, heap_free=heap_free,
                       fw=fw, time=time)
    status.update({"sensors": sensors, "sensor_err": errs, "control": control,
                   "alerts": _alerts(stale, sensors, control, errs)})
    return status


def empty_status(*, uptime_s: int, source: str = "mock-replay", boot_count: Optional[int] = None,
                 net_mode: str = "STA") -> dict:
    """Status served before the first ALL+CTRL snapshot after boot (seq 0, stale)."""
    status = _envelope(seq=0, age_s=0.0, stale=True, uptime_s=uptime_s, boot_count=boot_count,
                       source=source, net_mode=net_mode, rssi_dbm=None, reset_reason=None,
                       heap_free=None, fw=None, time=None)
    status.update({
        "sensors": {k: None for k in SENSOR_KEYS + ("co2warm",)},
        "sensor_err": [],
        "control": {k: None for k in ("mode",) + RELAY_KEYS + ("fanWhy", "temp_ctrl",
                                                                "temp_src")},
        "alerts": [_alert("STALE", "alarm")],
    })
    return status
