import datetime as dt

from molddet.config import load_config
from molddet.system import AlarmState, camera_status, recommended_action, update_alarm

CFG = load_config(None)
T = dt.datetime(2026, 1, 1, 12)


def test_alarm_raise_latch_and_ack():
    a = update_alarm(AlarmState(), n_green=0, n_white=1, ts=T, acked=False, cfg=CFG)
    assert a.latched and a.type == "white" and a.active and a.since == T
    a2 = update_alarm(a, 0, 0, T + dt.timedelta(hours=1), False, CFG)
    assert a2.latched and not a2.active and a2.since == T      # latched but no longer active
    a3 = update_alarm(a2, 0, 0, T + dt.timedelta(hours=2), True, CFG)
    assert not a3.latched and a3.type is None


def test_green_outranks_white():
    a = update_alarm(AlarmState(), 1, 1, T, False, CFG)
    assert a.type == "green"


def test_status_priority_and_actions():
    a_w = AlarmState(True, "white", T, True)
    assert camera_status(a_w, False, False, False) == "ALARM_WHITE"
    assert camera_status(a_w, True, False, False) == "DEGRADED"
    assert camera_status(AlarmState(), False, True, False) == "WATCH"
    assert camera_status(AlarmState(), False, False, True) == "BASELINE_BUILDING"
    assert camera_status(AlarmState(), False, False, False) == "OK"
    assert camera_status(AlarmState(True, "green", T, True), False, True, True) == "ALARM_GREEN"
    assert recommended_action("ALARM_WHITE") == "reduce_airflow_and_inspect"
    assert recommended_action("ALARM_GREEN") == "inspect_and_remove_patch"
    assert recommended_action("DEGRADED") == "check_camera_lighting"
    assert recommended_action("OK") == "none"


def test_no_latch_config(tmp_path):
    import json
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"alarm": {"latch": False}}))
    cfg = load_config(p)
    a = update_alarm(AlarmState(), 0, 1, T, False, cfg)
    a2 = update_alarm(a, 0, 0, T, False, cfg)
    assert not a2.latched and not a2.active
