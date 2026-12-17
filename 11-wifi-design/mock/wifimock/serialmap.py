"""Status JSON -> the firmware's ALL and CTRL serial lines (inverse of build_status).

Formats as printed by automatic_control_code.ino (see 10-data-logging/docs/formats.md):
t1/t2/tavg %.2f, airT/rh %.1f, soil and co2 %d, ERR for no reading, flags 0/1.
"""
from typing import List, Optional

_ALL_FORMAT = (("t1", ".2f"), ("t2", ".2f"), ("tavg", ".2f"), ("airT", ".1f"), ("rh", ".1f"),
               ("soil1", "d"), ("soil2", "d"), ("soil", "d"), ("co2", "d"))


def _fmt(value: Optional[float], spec: str) -> str:
    return "ERR" if value is None else format(value, spec)


def to_serial_lines(status: dict) -> List[str]:
    """Return [ALL line, CTRL line], or [] when there is no snapshot yet (seq 0)."""
    if status["sample"]["seq"] == 0:
        return []
    s, c = status["sensors"], status["control"]
    fields = [f"{k}={_fmt(s[k], spec)}" for k, spec in _ALL_FORMAT]
    fields.append(f"co2warm={int(bool(s['co2warm']))}")
    all_line = "ALL," + ",".join(fields)
    ctrl_line = (f"CTRL,mode={c['mode']},fan={int(c['fan'])},hum={int(c['hum'])},"
                 f"cool={int(c['cool'])},pump={int(c['pump'])},fanWhy={c['fanWhy']}")
    return [all_line, ctrl_line]
