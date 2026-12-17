"""build_status: serial row (ALL+CTRL) -> schema-valid JSON dict."""
import copy

import pytest

from conftest import make_row
from wifimock.status import STALE_AFTER_S, build_status, empty_status


def codes(status):
    return [a["code"] for a in status["alerts"]]


def test_normal_row_maps_fields_and_validates(validator):
    st = build_status(make_row(), seq=12, age_s=1.0, uptime_s=60, boot_count=1)
    validator.validate(st)
    assert st["schema"] == "fyp-sensor-status/1"
    assert st["sensors"]["airT"] == 20.3
    assert st["sensors"]["co2"] == 970
    assert st["sensors"]["co2warm"] is False
    assert st["control"] == {"mode": "AUTO", "fan": True, "hum": False, "cool": False,
                             "pump": False, "pump_blocked": False, "fanWhy": "CO2",
                             "temp_ctrl": 20.3, "temp_src": "airT"}
    assert st["sample"] == {"seq": 12, "age_s": 1.0, "stale": False, "time": None}
    assert st["device"]["uptime_s"] == 60
    assert st["sensor_err"] == []


def test_input_row_is_not_mutated():
    row = make_row()
    before = copy.deepcopy(row)
    build_status(row, seq=1, age_s=0.0, uptime_s=5)
    assert row == before


def test_err_values_become_null_and_are_listed(validator):
    st = build_status(make_row(airT=None, rh=None, temp_ctrl=19.81), seq=3, age_s=0.5,
                      uptime_s=15)
    validator.validate(st)
    assert st["sensors"]["airT"] is None and st["sensors"]["rh"] is None
    assert st["sensor_err"] == ["airT", "rh"]
    assert st["control"]["temp_src"] == "tavg"
    assert st["control"]["temp_ctrl"] == 19.81
    assert "SENSOR_ERR" in codes(st)


def test_both_temperature_sources_lost_gives_null_control_temp(validator):
    st = build_status(make_row(t1=None, t2=None, tavg=None, airT=None, rh=None),
                      seq=1, age_s=0.0, uptime_s=5)
    validator.validate(st)
    assert st["control"]["temp_ctrl"] is None
    assert st["control"]["temp_src"] is None
    assert st["sensor_err"] == ["t1", "t2", "tavg", "airT", "rh"]


def test_stale_flag_threshold():
    fresh = build_status(make_row(), seq=1, age_s=STALE_AFTER_S, uptime_s=20)
    stale = build_status(make_row(), seq=1, age_s=STALE_AFTER_S + 0.1, uptime_s=20)
    assert fresh["sample"]["stale"] is False
    assert stale["sample"]["stale"] is True
    assert codes(stale)[0] == "STALE"
    assert stale["alerts"][0]["level"] == "alarm"


def test_manual_mode_is_an_alarm():
    st = build_status(make_row(mode="MANUAL", cool=1), seq=1, age_s=0.0, uptime_s=5)
    alert = next(a for a in st["alerts"] if a["code"] == "MANUAL_MODE")
    assert alert["level"] == "alarm"


@pytest.mark.parametrize("kw,code", [
    ({"airT": 25.1, "temp_ctrl": 25.1}, "T_HIGH"),
    ({"airT": 17.9, "temp_ctrl": 17.9}, "T_LOW"),
    ({"rh": 84.9}, "RH_LOW"),
    ({"rh": 90.1}, "RH_HIGH"),
    ({"co2": 1001}, "CO2_HIGH"),
    ({"co2warm": 1}, "CO2_WARMUP"),
])
def test_range_alerts(kw, code):
    st = build_status(make_row(**kw), seq=1, age_s=0.0, uptime_s=5)
    assert code in codes(st)


def test_values_on_band_edges_give_no_range_alert():
    row = make_row(airT=25.0, temp_ctrl=25.0, rh=85.0, co2=1000)
    st = build_status(row, seq=1, age_s=0.0, uptime_s=5)
    assert not {"T_HIGH", "T_LOW", "RH_LOW", "RH_HIGH", "CO2_HIGH"} & set(codes(st))
    row = make_row(airT=18.0, temp_ctrl=18.0, rh=90.0)
    st = build_status(row, seq=1, age_s=0.0, uptime_s=5)
    assert not {"T_HIGH", "T_LOW", "RH_LOW", "RH_HIGH"} & set(codes(st))


def test_co2_high_is_not_raised_during_warmup():
    st = build_status(make_row(co2=1500, co2warm=1), seq=1, age_s=0.0, uptime_s=5)
    assert "CO2_HIGH" not in codes(st)
    assert "CO2_WARMUP" in codes(st)


def test_temp_ctrl_is_recomputed_from_airT_then_tavg():
    st = build_status(make_row(airT=None, tavg=22.0, temp_ctrl=None), seq=1, age_s=0,
                      uptime_s=5)
    assert st["control"]["temp_ctrl"] == 22.0


def test_options_are_passed_through(validator):
    st = build_status(make_row(), seq=1, age_s=0.0, uptime_s=5, source="mock-synthetic",
                      net_mode="AP", rssi_dbm=None, reset_reason="BROWNOUT",
                      heap_free=150000, fw="2026-12-17", time="2026-12-17T10:00:00")
    validator.validate(st)
    assert st["source"] == "mock-synthetic"
    assert st["net"] == {"mode": "AP", "rssi_dbm": None}
    assert st["device"]["reset_reason"] == "BROWNOUT"
    assert st["sample"]["time"] == "2026-12-17T10:00:00"


def test_bad_mode_or_flag_raises():
    with pytest.raises(ValueError):
        build_status(make_row(mode="HALF"), seq=1, age_s=0.0, uptime_s=5)
    with pytest.raises(ValueError):
        build_status(make_row(fan=2), seq=1, age_s=0.0, uptime_s=5)
    with pytest.raises(ValueError):
        build_status(make_row(), seq=-1, age_s=0.0, uptime_s=5)
    with pytest.raises(ValueError):
        build_status(make_row(), seq=1, age_s=-1.0, uptime_s=5)


def test_empty_status_before_first_snapshot(validator):
    st = empty_status(uptime_s=3)
    validator.validate(st)
    assert st["sample"]["seq"] == 0
    assert st["sample"]["stale"] is True
    assert all(v is None for v in st["sensors"].values())
    assert all(v is None for v in st["control"].values())
    assert codes(st) == ["STALE", "REBOOTED"]
    assert st["sensor_err"] == []


# --- review fixes (opus-review M3, M5): NaN -> null, REBOOTED, PUMP_BLOCKED ---------------
NAN = float("nan")


@pytest.mark.parametrize("key", ["t1", "t2", "tavg", "airT", "rh", "soil1", "soil2", "soil",
                                 "co2"])
def test_nan_sensor_becomes_json_null(key, validator):
    st = build_status(make_row(**{key: NAN}), seq=1, age_s=0.0, uptime_s=900)
    validator.validate(st)
    assert st["sensors"][key] is None
    assert key in st["sensor_err"]
    import json
    json.dumps(st, allow_nan=False)          # must not raise: no NaN/Infinity literal


def test_nan_airt_falls_back_to_tavg_for_control_temp():
    st = build_status(make_row(airT=NAN, tavg=22.0), seq=1, age_s=0.0, uptime_s=900)
    assert st["control"]["temp_src"] == "tavg"
    assert st["control"]["temp_ctrl"] == 22.0


def test_infinity_is_also_null():
    st = build_status(make_row(rh=float("inf")), seq=1, age_s=0.0, uptime_s=900)
    assert st["sensors"]["rh"] is None


def test_reboot_alert_when_uptime_under_ten_minutes():
    st = build_status(make_row(), seq=1, age_s=0.0, uptime_s=599, boot_count=4,
                      reset_reason="POWERON")
    alert = next(a for a in st["alerts"] if a["code"] == "REBOOTED")
    assert alert["level"] == "warn"
    st = build_status(make_row(), seq=1, age_s=0.0, uptime_s=600, boot_count=4)
    assert "REBOOTED" not in codes(st)


@pytest.mark.parametrize("reason", ["BROWNOUT", "PANIC", "INT_WDT", "TASK_WDT", "WDT"])
def test_abnormal_reset_reason_makes_reboot_an_alarm(reason):
    st = build_status(make_row(), seq=1, age_s=0.0, uptime_s=30, boot_count=4,
                      reset_reason=reason)
    alert = next(a for a in st["alerts"] if a["code"] == "REBOOTED")
    assert alert["level"] == "alarm"


def test_boot_count_change_since_last_poll_raises_reboot_alert_after_uptime_window():
    st = build_status(make_row(), seq=1, age_s=0.0, uptime_s=5000, boot_count=5,
                      prev_boot_count=4)
    assert "REBOOTED" in codes(st)
    st = build_status(make_row(), seq=1, age_s=0.0, uptime_s=5000, boot_count=5,
                      prev_boot_count=5)
    assert "REBOOTED" not in codes(st)
    st = build_status(make_row(), seq=1, age_s=0.0, uptime_s=5000, boot_count=None,
                      prev_boot_count=4)
    assert "REBOOTED" not in codes(st)


def test_pump_blocked_is_a_control_field_and_an_alarm(validator):
    st = build_status(make_row(pump_blocked=1), seq=1, age_s=0.0, uptime_s=900)
    validator.validate(st)
    assert st["control"]["pump_blocked"] is True
    alert = next(a for a in st["alerts"] if a["code"] == "PUMP_BLOCKED")
    assert alert["level"] == "alarm"


def test_pump_blocked_defaults_to_false_for_legacy_rows():
    st = build_status(make_row(), seq=1, age_s=0.0, uptime_s=900)
    assert st["control"]["pump_blocked"] is False
    assert "PUMP_BLOCKED" not in codes(st)


def test_pump_blocked_must_be_a_flag():
    with pytest.raises(ValueError):
        build_status(make_row(pump_blocked=2), seq=1, age_s=0.0, uptime_s=900)
