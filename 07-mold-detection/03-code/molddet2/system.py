"""Alarm latch, camera status and recommended action (design 6.3, 7.2). Advisory only: never acts automatically."""
from __future__ import annotations

from .config import Config
from .state import AlarmState

PRIORITY = ("ALARM_GREEN", "ALARM_WHITE", "DEGRADED", "WATCH", "PAUSED_WATERING", "BASELINE_BUILDING", "OK")   # alarms outrank DEGRADED (review C1)
ACTIONS = {"ALARM_WHITE": "inspect", "ALARM_GREEN": "inspect_and_remove_patch", "DEGRADED": "check_camera_lighting"}
ALARM_LABELS = {"GREEN_MOLD": "green", "GREEN_AFTER_WHITE": "green", "WHITE_ANOMALY": "white"}


def update_alarm(prev: AlarmState, labels: list[str], t: float, acked: bool, cfg: Config) -> AlarmState:
    """Latch until ack. Green outranks white. `labels` are the labels of all current regions."""
    base = AlarmState() if acked else prev
    kinds = {ALARM_LABELS[x] for x in labels if x in ALARM_LABELS}
    if kinds:
        now = "green" if "green" in kinds else "white"
        kind = "green" if "green" in (now, base.type if base.latched else None) else "white"
        return AlarmState(cfg["alarm.latch"], kind, base.since if base.latched and base.since else t, True)
    if base.latched and cfg["alarm.latch"]:
        return AlarmState(True, base.type, base.since, False)
    return AlarmState()


def camera_status(alarm: AlarmState, degraded: str, watch: bool, building: bool, paused: bool = False) -> str:
    """A latched or active alarm is never hidden by DEGRADED: the degraded reason goes in the message and the
    `degraded` flag (review C1)."""
    if alarm.active or alarm.latched:
        return "ALARM_GREEN" if alarm.type == "green" else "ALARM_WHITE"
    if degraded:
        return "DEGRADED"
    if watch:
        return "WATCH"
    if paused:      # v2.1 item 1: a logged or auto-detected watering pause is not a fault
        return "PAUSED_WATERING"
    return "BASELINE_BUILDING" if building else "OK"


def recommended_action(status: str, degraded: str = "") -> str:
    if status == "DEGRADED" and "card" in degraded:
        return "clean_or_replace_card"
    return ACTIONS.get(status, "none")


def combine_status(statuses: list[str]) -> str:
    return min(statuses, key=PRIORITY.index) if statuses else "OK"
