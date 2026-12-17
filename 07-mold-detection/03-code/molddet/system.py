"""Alarm latch and camera/system status (design 1.12)."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from .config import Config

PRIORITY = ("DEGRADED", "ALARM_GREEN", "ALARM_WHITE", "WATCH", "BASELINE_BUILDING", "OK")
_ACTIONS = {
    "ALARM_WHITE": "reduce_airflow_and_inspect",
    "ALARM_GREEN": "inspect_and_remove_patch",
    "DEGRADED": "check_camera_lighting",
}


@dataclass(frozen=True)
class AlarmState:
    latched: bool = False
    type: str | None = None
    since: dt.datetime | None = None
    active: bool = False


def update_alarm(prev: AlarmState, n_green: int, n_white: int, ts: dt.datetime, acked: bool,
                 cfg: Config) -> AlarmState:
    base = AlarmState() if acked else prev
    need = cfg["alarm.min_cells"]
    now = "green" if n_green >= need else ("white" if n_white >= need else None)
    latch = cfg["alarm.latch"]
    if now is not None:
        kept = base.type if base.latched else None
        kind = "green" if "green" in (kept, now) else "white"
        since = base.since if base.latched and base.since else ts
        return AlarmState(latch, kind, since, True)
    if base.latched and latch:
        return AlarmState(True, base.type, base.since, False)
    return AlarmState()


def camera_status(alarm: AlarmState, degraded: bool, watch: bool, building: bool) -> str:
    if degraded:
        return "DEGRADED"
    if alarm.active or alarm.latched:
        return "ALARM_GREEN" if alarm.type == "green" else "ALARM_WHITE"
    if watch:
        return "WATCH"
    return "BASELINE_BUILDING" if building else "OK"


def recommended_action(status: str) -> str:
    return _ACTIONS.get(status, "none")


def combine_status(statuses: list[str]) -> str:
    return min(statuses, key=PRIORITY.index) if statuses else "OK"
