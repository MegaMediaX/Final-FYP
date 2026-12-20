"""Input validation for everything that reaches the server."""
import math

LIMITS = {
    "co2_fan_on": (600, 2000), "co2_fan_off": (400, 1800), "rh_fan_on": (90, 99), "rh_fan_off": (85, 97),
    "rh_hum_on": (70, 92), "rh_hum_off": (75, 95), "t_cool_on": (20, 25), "t_cool_off": (18, 23),
    "soil_pump_on": (30, 80),
}
DEFAULT_SETPOINTS = {
    "co2_fan_on": 1000, "co2_fan_off": 800, "rh_fan_on": 95, "rh_fan_off": 90, "rh_hum_on": 85,
    "rh_hum_off": 90, "t_cool_on": 24, "t_cool_off": 21, "soil_pump_on": 60,
}
GAPS = (("co2_fan_on", "co2_fan_off", 100), ("rh_fan_on", "rh_fan_off", 2),
        ("rh_hum_off", "rh_hum_on", 2), ("t_cool_on", "t_cool_off", 2))
SENSOR_RANGES = {
    "t1": (-55, 125), "t2": (-55, 125), "tavg": (-55, 125), "airT": (-40, 80), "rh": (0, 100),
    "soil1": (0, 100), "soil2": (0, 100), "soil": (0, 100), "co2": (0, 10000),
}
ALERT_CODES = {"STALE", "REBOOTED", "PUMP_BLOCKED", "MANUAL_MODE", "SENSOR_ERR", "CO2_WARMUP", "T_HIGH",
               "T_LOW", "RH_HIGH", "RH_LOW", "CO2_HIGH", "WATER_LOW"}
LEVELS = {"info", "warn", "alarm"}
INTERVAL_HOURS = (1, 168)
MAX_BAYS = 16


class Invalid(ValueError):
    def __init__(self, message: str, field: str = None):
        super().__init__(message)
        self.field = field


def is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_number(value) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and abs(value) < 1e12 and math.isfinite(value))


def require(condition, message: str, field: str = None) -> None:
    if not condition:
        raise Invalid(message, field)


def fields(body, required: set, optional: set = frozenset()) -> None:
    require(isinstance(body, dict), "body must be a JSON object")
    for key in body:
        require(key in required or key in optional, f"unknown field: {key}"[:80], str(key)[:40])
    for key in sorted(required):
        require(key in body, f"missing field: {key}", key)


def setpoints(patch, current: dict) -> dict:
    """Return current merged with patch, or raise. current is not modified."""
    fields(patch, set(), set(LIMITS))
    require(patch, "no set points given")
    merged = {**current, **patch}
    for key, (low, high) in LIMITS.items():
        require(is_int(merged[key]) and low <= merged[key] <= high,
                f"{key} must be an integer from {low} to {high}", key)
    for high_key, low_key, gap in GAPS:
        require(merged[high_key] - merged[low_key] >= gap,
                f"{high_key} must be at least {gap} above {low_key}", high_key if high_key in patch else low_key)
    return merged


def command(body) -> tuple:
    """Return (target, action, number) for POST /commands."""
    fields(body, {"actuator", "action"}, {"seconds"})
    target, action = body["actuator"], body["action"]
    require(target in ("fan", "hum", "cool", "pump"), "actuator must be fan, hum, cool or pump", "actuator")
    allowed = ("pulse", "off") if target == "pump" else ("on", "off")
    require(action in allowed, f"action for {target} must be {' or '.join(allowed)}", "action")
    if action == "pulse":
        seconds = body.get("seconds")
        require(is_int(seconds) and 1 <= seconds <= 30, "seconds must be an integer from 1 to 30", "seconds")
        return target, action, seconds
    require("seconds" not in body, "seconds is only for a pump pulse", "seconds")
    return target, action, 0


def mode(body) -> tuple:
    fields(body, {"mode"}, {"duration_s"})
    require(body["mode"] in ("AUTO", "MANUAL"), "mode must be AUTO or MANUAL", "mode")
    if body["mode"] == "AUTO":
        require("duration_s" not in body, "duration_s is only for MANUAL", "duration_s")
        return "mode", "auto", 0
    duration = body.get("duration_s", 300)
    require(is_int(duration) and 30 <= duration <= 900, "duration_s must be an integer from 30 to 900",
            "duration_s")
    return "mode", "manual", duration


def mold(body) -> dict:
    fields(body, {"verdict", "detector"}, {"score", "threshold", "camera", "note", "simulated", "bay"})
    require(body["verdict"] in ("NORMAL", "SUSPECT", "CANNOT_JUDGE"),
            "verdict must be NORMAL, SUSPECT or CANNOT_JUDGE", "verdict")
    for key, size in (("detector", 40), ("camera", 16), ("note", 200)):
        value = body.get(key)
        if key == "detector" or value is not None:
            require(isinstance(value, str) and 0 < len(value) <= size and value.isprintable(),
                    f"{key} must be 1 to {size} printable characters", key)
    for key in ("score", "threshold"):
        require(body.get(key) is None or is_number(body[key]), f"{key} must be a number", key)
    require(isinstance(body.get("simulated", False), bool), "simulated must be true or false", "simulated")
    result = {key: body.get(key) for key in ("verdict", "detector", "score", "threshold", "camera", "note")}
    bay = body.get("bay")
    require(bay is None or (is_int(bay) and 1 <= bay <= MAX_BAYS), f"bay must be 1 to {MAX_BAYS}", "bay")
    return {**result, "bay": bay, "simulated": body.get("simulated", False)}


def mold_schedule(body, bay_count: int) -> dict:
    fields(body, {"enabled", "interval_hours", "selected_bays"})
    require(isinstance(body["enabled"], bool), "enabled must be true or false", "enabled")
    low, high = INTERVAL_HOURS
    require(is_int(body["interval_hours"]) and low <= body["interval_hours"] <= high,
            f"interval_hours must be an integer from {low} to {high}", "interval_hours")
    bays = body["selected_bays"]
    require(isinstance(bays, list) and len(bays) <= bay_count and all(is_int(b) and 1 <= b <= bay_count for b in bays)
            and len(set(bays)) == len(bays), f"selected_bays must be different numbers from 1 to {bay_count}",
            "selected_bays")
    require(bays or not body["enabled"], "choose at least one bay", "selected_bays")
    return {"enabled": body["enabled"], "interval_hours": body["interval_hours"], "selected_bays": sorted(bays)}


def status(s) -> None:
    """Check the fyp-sensor-status/1 payload before it is stored or shown."""
    fields(s, {"schema", "source", "device", "net", "sample", "sensors", "sensor_err", "control", "alerts"})
    require(s["schema"] == "fyp-sensor-status/1", "unknown status schema")
    require(s["source"] in ("board", "mock-replay", "mock-synthetic"), "unknown source")
    device, sensors, control = s["device"], s["sensors"], s["control"]
    fields(device, {"uptime_s", "boot_count", "reset_reason", "heap_free", "fw"})
    require(is_int(device["uptime_s"]) and device["uptime_s"] >= 0, "bad uptime_s")
    for key in ("reset_reason", "fw"):
        require(device[key] is None or (isinstance(device[key], str) and len(device[key]) <= 24), f"bad {key}")
    for key in ("boot_count", "heap_free"):
        require(device[key] is None or is_int(device[key]), f"bad {key}")
    fields(s["net"], {"mode", "rssi_dbm"})
    require(s["net"]["mode"] in ("STA", "AP") and (s["net"]["rssi_dbm"] is None or is_int(s["net"]["rssi_dbm"])),
            "bad net")
    fields(s["sample"], {"seq", "age_s", "stale", "time"})
    require(is_int(s["sample"]["seq"]) and 0 <= s["sample"]["seq"] < 2**32, "bad seq")
    require(is_number(s["sample"]["age_s"]) and isinstance(s["sample"]["stale"], bool), "bad sample")
    require(s["sample"]["time"] is None, "the board has no clock: time must be null")
    fields(sensors, set(SENSOR_RANGES) | {"co2warm"})
    for key, (low, high) in SENSOR_RANGES.items():
        value = sensors[key]
        require(value is None or (is_number(value) and low <= value <= high), f"{key} out of range", key)
    require(sensors["co2warm"] is None or isinstance(sensors["co2warm"], bool), "bad co2warm")
    require(isinstance(s["sensor_err"], list) and len(s["sensor_err"]) <= 9
            and all(isinstance(k, str) and k in SENSOR_RANGES for k in s["sensor_err"]), "bad sensor_err")
    fields(control, {"mode", "fan", "hum", "cool", "pump", "pump_blocked", "fanWhy", "temp_ctrl", "temp_src"},
           {"heat", "water_ok"})
    for key in ("heat", "water_ok"):
        require(isinstance(control.get(key, False), bool), f"bad {key}")
    require(control["mode"] in ("AUTO", "MANUAL"), "bad mode")
    for key in ("fan", "hum", "cool", "pump", "pump_blocked"):
        require(isinstance(control[key], bool), f"bad {key}")
    require(control["fanWhy"] in ("-", "CO2", "RH", "CO2+RH"), "bad fanWhy")
    require(control["temp_ctrl"] is None or is_number(control["temp_ctrl"]), "bad temp_ctrl")
    require(control["temp_src"] in ("airT", "tavg", None), "bad temp_src")
    require(isinstance(s["alerts"], list) and len(s["alerts"]) <= 12, "bad alerts")
    for item in s["alerts"]:
        fields(item, {"code", "level"})
        require(isinstance(item["code"], str) and item["code"] in ALERT_CODES
                and isinstance(item["level"], str) and item["level"] in LEVELS, "bad alert")


def sync(body) -> None:
    fields(body, {"proto", "status", "setpoints", "manual_left_s", "remote", "acks"})
    require(body["proto"] == "fyp-iot/1", "unknown proto")
    status(body["status"])
    fields(body["setpoints"], set(LIMITS))
    require(all(is_int(v) and -100000 < v < 100000 for v in body["setpoints"].values()), "bad setpoints")
    require(is_int(body["manual_left_s"]) and 0 <= body["manual_left_s"] <= 900, "bad manual_left_s")
    require(isinstance(body["remote"], bool), "bad remote")
    require(isinstance(body["acks"], list) and len(body["acks"]) <= 16, "bad acks")
    for ack in body["acks"]:
        fields(ack, {"id", "result"})
        require(is_int(ack["id"]) and 0 < ack["id"] < 2**32, "bad ack id")
        require(isinstance(ack["result"], str) and len(ack["result"]) <= 20 and ack["result"].isprintable(),
                "bad ack result")
