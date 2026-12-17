import pytest
from fyplog import checks as C
from fyplog.parse import parse_lines
from fyplog.table import build_table
import synth


def tbl(lines):
    return build_table(parse_lines(lines))


def rep(n, **kw):
    out = []
    for _ in range(n):
        out += synth.pair(**kw)
    return out


def status(results, name):
    return next(r for r in results if r.name == name).status


# ---------------- step 2 fans / step 3 humidifier (manual command response) -------------
def test_fans_manual_commands_pass():
    t = tbl(rep(1) + [synth.cmd("F1")] + rep(1, mode="MANUAL", fan=1) +
            [synth.cmd("F0")] + rep(1, mode="MANUAL", fan=0))
    r = C.step2_fans(t)
    assert [x.status for x in r] == ["PASS"]


def test_fans_command_without_effect_fails():
    t = tbl(rep(1) + [synth.cmd("F1")] + rep(1, mode="MANUAL", fan=0))
    r = C.step2_fans(t)
    assert r[0].status == "FAIL" and "F1" in r[0].detail


def test_fans_no_commands_is_nodata():
    assert C.step2_fans(tbl(rep(3)))[0].status == "NODATA"


def test_fans_only_on_command_seen_is_warn():
    t = tbl(rep(1) + [synth.cmd("F1")] + rep(1, mode="MANUAL", fan=1))
    assert C.step2_fans(t)[0].status == "WARN"


def test_humidifier_manual_commands():
    ok = tbl(rep(1) + [synth.cmd("H1")] + rep(1, mode="MANUAL", hum=1) +
             [synth.cmd("H0")] + rep(1, mode="MANUAL", hum=0))
    assert C.step3_humidifier(ok)[0].status == "PASS"
    bad = tbl(rep(1) + [synth.cmd("H0")] + rep(1, mode="MANUAL", hum=1))
    assert C.step3_humidifier(bad)[0].status == "FAIL"


def test_command_at_end_of_log_has_no_response_row_and_is_ignored():
    t = tbl(rep(1) + [synth.cmd("F1")])
    assert C.step2_fans(t)[0].status == "NODATA"


# ---------------- step 4 pump ---------------------------------------------------------
def test_pump_manual_pulse_seen():
    t = tbl(rep(1) + [synth.cmd("P")] + rep(1, mode="MANUAL", pump=1) + rep(1, mode="MANUAL"))
    r = C.step4_pump(t)
    assert status(r, "pump.manual_pulse") == "PASS"


def test_pump_manual_pulse_missed_between_prints_is_warn_not_fail():
    t = tbl(rep(1) + [synth.cmd("P")] + rep(2, mode="MANUAL"))
    assert status(C.step4_pump(t), "pump.manual_pulse") == "WARN"


def test_pump_manual_pulse_check_ignores_other_commands():
    t = tbl(rep(1) + [synth.cmd("F1")] + rep(1, mode="MANUAL", fan=1))
    assert status(C.step4_pump(t), "pump.manual_pulse") == "NODATA"


def test_pump_lockout_ok_when_pulses_10min_apart():
    lines = rep(1, soil1=40, soil2=40, pump=1) + rep(125, soil1=40, soil2=40) + \
        rep(1, soil1=40, soil2=40, pump=1) + rep(2, soil1=40, soil2=40)
    assert status(C.step4_pump(tbl(lines)), "pump.lockout_10min") == "PASS"


def test_pump_lockout_violation_between_pulses():
    lines = rep(1, soil=40, soil1=40, soil2=40, pump=1) + rep(20, soil1=40, soil2=40) + \
        rep(1, soil1=40, soil2=40, pump=1)
    r = C.step4_pump(tbl(lines))
    assert status(r, "pump.lockout_10min") == "FAIL"


def test_pump_pulse_after_reset_within_lockout_fails():
    lines = rep(1, soil1=30, soil2=30, pump=1) + rep(3, soil1=30, soil2=30) + synth.boot() + \
        rep(1, soil1=30, soil2=30, pump=1)
    assert status(C.step4_pump(tbl(lines)), "pump.lockout_10min") == "FAIL"


def test_pump_pulse_right_after_boot_is_warned():
    lines = synth.boot() + rep(1, soil1=30, soil2=30, pump=1)
    r = C.step4_pump(tbl(lines))
    assert status(r, "pump.boot_pulse") == "WARN"


def test_pump_no_boot_pulse_passes_and_no_data_when_no_boot():
    assert status(C.step4_pump(tbl(synth.boot() + rep(3))), "pump.boot_pulse") == "PASS"
    assert status(C.step4_pump(tbl(rep(3))), "pump.boot_pulse") == "NODATA"


def test_pump_auto_pulse_requires_dry_soil():
    wet = tbl(rep(2, soil1=80, soil2=80) + rep(1, soil1=80, soil2=80, pump=1))
    assert status(C.step4_pump(wet), "pump.only_when_dry") == "FAIL"
    dry = tbl(rep(2, soil1=50, soil2=50) + rep(1, soil1=50, soil2=50, pump=1))
    assert status(C.step4_pump(dry), "pump.only_when_dry") == "PASS"


def test_pump_no_pulses_gives_nodata():
    r = C.step4_pump(tbl(rep(5)))
    assert status(r, "pump.lockout_10min") == "NODATA" and status(r, "pump.only_when_dry") == "NODATA"


# ---------------- step 5 cooler ------------------------------------------------------
def cool_cycle(on_rows, off_rows, hot=25.0, cold=20.0):
    return rep(on_rows, airT=hot, cool=1) + rep(off_rows, airT=cold, cool=0)


def test_cooler_thresholds_and_min_times_pass():
    t = tbl(rep(2, airT=23.0) + rep(1, airT=24.5, cool=1) + rep(40, airT=22.0, cool=1) +
            rep(1, airT=20.9, cool=0) + rep(40, airT=22.0, cool=0))
    r = C.step5_cooler(t)
    assert status(r, "cooler.thresholds") == "PASS"
    assert status(r, "cooler.min_times_3min") == "PASS"


def test_cooler_on_below_threshold_fails():
    t = tbl(rep(3, airT=22.0) + rep(1, airT=22.0, cool=1) + rep(2, airT=22.0, cool=1))
    assert status(C.step5_cooler(t), "cooler.thresholds") == "FAIL"


def test_cooler_off_above_21_fails():
    t = tbl(rep(1, airT=25.0, cool=1) + rep(60, airT=23.0, cool=1) + rep(2, airT=23.0, cool=0))
    assert status(C.step5_cooler(t), "cooler.thresholds") == "FAIL"


def test_cooler_min_on_violation():
    t = tbl(rep(1, airT=20, cool=0) + rep(2, airT=25.0, cool=1) + rep(2, airT=20.0, cool=0) +
            rep(40, airT=20.0, cool=0))
    assert status(C.step5_cooler(t), "cooler.min_times_3min") == "FAIL"


def test_cooler_min_off_violation_across_reset():
    t = tbl(rep(1, airT=25.0, cool=0) + rep(3, airT=25.0, cool=1) + synth.boot() +
            rep(1, airT=25.0, cool=0) + rep(3, airT=25.0, cool=1))
    r = C.step5_cooler(t)
    assert status(r, "cooler.min_times_3min") == "FAIL"
    assert "reset" in next(x for x in r if x.name == "cooler.min_times_3min").detail


def test_cooler_uses_tavg_when_dht_err():
    t = tbl(rep(1, airT=None, rh=None, t1=22, t2=22) +
            rep(2, airT=None, rh=None, t1=26, t2=26, cool=1))
    assert status(C.step5_cooler(t), "cooler.thresholds") == "PASS"


def test_cooler_manual_rows_excluded():
    t = tbl(rep(2, airT=20.0, cool=0, mode="MANUAL") + rep(2, airT=20.0, cool=1, mode="MANUAL"))
    assert status(C.step5_cooler(t), "cooler.thresholds") == "NODATA"


def test_cooler_pulldown_reaches_18():
    temps = [25.2, 24.0, 22.0, 19.0, 17.9]
    lines = []
    for x in temps:
        lines += synth.pair(airT=x, cool=1)
    r = C.step5_cooler(tbl(lines))
    pd = next(x for x in r if x.name == "cooler.pulldown_25_to_18")
    assert pd.status == "PASS" and "20" in pd.detail      # 4 rows * 5 s


def test_cooler_pulldown_not_reached_and_no_start():
    lines = []
    for x in [25.0, 23.0, 21.0]:
        lines += synth.pair(airT=x, cool=1)
    assert status(C.step5_cooler(tbl(lines)), "cooler.pulldown_25_to_18") == "WARN"
    assert status(C.step5_cooler(tbl(rep(3, airT=20.0))), "cooler.pulldown_25_to_18") == "NODATA"


# ---------------- step 6 auto-mode ---------------------------------------------------
def long_ok(n=800, **kw):
    base = dict(airT=22.0, rh=87.0, co2=700)
    base.update(kw)
    return rep(n, **base)


def test_auto_bands_pass_over_full_run():
    r = C.step6_auto(tbl(long_ok()))
    for name in ("auto.temp_18_25", "auto.rh_85_90", "auto.co2_below_1000"):
        assert status(r, name) == "PASS", name
    assert status(r, "auto.run_length") == "PASS"


def test_auto_short_run_is_warn_on_length():
    r = C.step6_auto(tbl(long_ok(10)))
    assert status(r, "auto.run_length") == "WARN"
    assert status(r, "auto.temp_18_25") == "PASS"


def test_auto_out_of_band_fails_with_fraction_and_extremes():
    t = tbl(long_ok(80) + long_ok(20, airT=27.0))
    r = next(x for x in C.step6_auto(t) if x.name == "auto.temp_18_25")
    assert r.status == "FAIL" and "27.0" in r.detail and "80.0%" in r.detail


def test_auto_co2_ignored_while_warming_up_and_err():
    t = tbl(rep(40, co2=3000, co2warm=1) + rep(40, co2=None, co2warm=0) + long_ok(40))
    assert status(C.step6_auto(t), "auto.co2_below_1000") == "PASS"
    t2 = tbl(rep(40, co2=1500, co2warm=0))
    assert status(C.step6_auto(t2), "auto.co2_below_1000") == "FAIL"


def test_auto_manual_rows_excluded_and_no_auto_is_nodata():
    t = tbl(rep(5, mode="MANUAL", airT=40.0))
    r = C.step6_auto(t)
    for name in ("auto.temp_18_25", "auto.rh_85_90", "auto.co2_below_1000", "auto.run_length",
                 "relay.fan_hysteresis", "relay.humidifier_85_90", "relay.failsafe_err"):
        assert status(r, name) == "NODATA", name


def test_fan_transitions_follow_thresholds():
    ok = tbl(rep(2, co2=900) + rep(2, co2=1100, fan=1, fanWhy="CO2") +
             rep(2, co2=850, fan=1, fanWhy="CO2") + rep(2, co2=790, fan=0))
    assert status(C.step6_auto(ok), "relay.fan_hysteresis") == "PASS"
    bad_on = tbl(rep(2, co2=900) + rep(2, co2=900, fan=1, fanWhy="CO2"))
    assert status(C.step6_auto(bad_on), "relay.fan_hysteresis") == "FAIL"
    bad_off = tbl(rep(2, co2=1100, fan=1) + rep(2, co2=950, fan=0))
    assert status(C.step6_auto(bad_off), "relay.fan_hysteresis") == "FAIL"


def test_fan_on_for_humidity_over_95():
    t = tbl(rep(2, rh=94.0, co2=500) + rep(2, rh=96.0, co2=500, fan=1, fanWhy="RH"))
    assert status(C.step6_auto(t), "relay.fan_hysteresis") == "PASS"


def test_fan_no_transitions_is_nodata():
    assert status(C.step6_auto(tbl(rep(5))), "relay.fan_hysteresis") == "NODATA"


def test_humidifier_hysteresis():
    ok = tbl(rep(2, rh=88.0) + rep(2, rh=84.0, hum=1) + rep(2, rh=88.0, hum=1) +
             rep(2, rh=90.5, hum=0))
    assert status(C.step6_auto(ok), "relay.humidifier_85_90") == "PASS"
    bad = tbl(rep(2, rh=88.0) + rep(2, rh=88.0, hum=1))
    assert status(C.step6_auto(bad), "relay.humidifier_85_90") == "FAIL"
    bad2 = tbl(rep(2, rh=84.0, hum=1) + rep(2, rh=86.0, hum=0))
    assert status(C.step6_auto(bad2), "relay.humidifier_85_90") == "FAIL"


def test_failsafe_devices_off_when_their_sensor_is_err():
    ok = tbl(rep(3, airT=None, rh=None, t1=None, t2=None, hum=0, cool=0, fan=0))
    assert status(C.step6_auto(ok), "relay.failsafe_err") == "PASS"
    bad = tbl(rep(3, airT=None, rh=None, hum=1))
    r = next(x for x in C.step6_auto(bad) if x.name == "relay.failsafe_err")
    assert r.status == "FAIL" and "humidifier" in r.detail
    bad_cool = tbl(rep(3, airT=None, rh=None, t1=None, t2=None, cool=1))
    assert status(C.step6_auto(bad_cool), "relay.failsafe_err") == "FAIL"


def test_failsafe_no_err_rows_is_nodata():
    assert status(C.step6_auto(tbl(rep(3))), "relay.failsafe_err") == "NODATA"


def test_fan_must_ignore_co2_during_warmup():
    bad = tbl(rep(3, co2=1500, co2warm=1, fan=1, fanWhy="CO2"))
    assert status(C.step6_auto(bad), "relay.co2_warmup_ignored") == "FAIL"
    ok = tbl(rep(3, co2=1500, co2warm=1))
    assert status(C.step6_auto(ok), "relay.co2_warmup_ignored") == "PASS"
    assert status(C.step6_auto(tbl(rep(3))), "relay.co2_warmup_ignored") == "NODATA"


def test_manual_mode_after_unknown_command_is_flagged():
    t = tbl(rep(1) + ["CMD,unknown=H0X"] + rep(1))
    r = C.step6_auto(t)
    assert status(r, "auto.no_unknown_commands") == "WARN"
    assert status(C.step6_auto(tbl(rep(3))), "auto.no_unknown_commands") == "PASS"


def test_manual_mode_switch_event_in_log_is_reported():
    t = tbl(rep(1) + ["MODE,MANUAL,cmd=H0"] + rep(1, mode="MANUAL") + ["MODE,AUTO"] + rep(1))
    assert status(C.step6_auto(t), "auto.manual_time") == "WARN"
    assert status(C.step6_auto(tbl(rep(2))), "auto.manual_time") == "PASS"


# ---------------- step 8 ---------------------------------------------------------------
def test_step8_hold_pass_and_fail():
    temps = [26.0, 25.5, 24.0] + [22.0] * 40
    ok = []
    for x in temps:
        ok += synth.pair(airT=x, cool=1)
    r = C.step8_pulldown(tbl(ok))
    assert status(r, "pulldown.time_to_band") == "PASS"
    assert status(r, "pulldown.hold_18_25") == "PASS"
    bad = ok + rep(30, airT=27.0, cool=1)
    assert status(C.step8_pulldown(tbl(bad)), "pulldown.hold_18_25") == "FAIL"


def test_step8_never_enters_band_fails():
    r = C.step8_pulldown(tbl(rep(10, airT=28.0, cool=1)))
    assert status(r, "pulldown.time_to_band") == "FAIL"
    assert status(r, "pulldown.hold_18_25") == "NODATA"


def test_step8_never_above_band_is_nodata_for_time():
    r = C.step8_pulldown(tbl(rep(10, airT=22.0)))
    assert status(r, "pulldown.time_to_band") == "NODATA"
    assert status(r, "pulldown.hold_18_25") == "PASS"


def test_step8_empty():
    r = C.step8_pulldown(tbl([]))
    assert {x.status for x in r} == {"NODATA"}


def test_run_all_returns_every_step_and_summary():
    results = C.run_all(tbl(long_ok(20)))
    steps = {r.step for r in results}
    assert steps == {2, 3, 4, 5, 6, 8}
    s = C.summarize(results)
    assert set(s) == {"PASS", "FAIL", "WARN", "NODATA"} and sum(s.values()) == len(results)
    assert "step" in C.format_results(results).lower()


def test_targets_are_configurable():
    t = tbl(long_ok(800, airT=26.0))
    assert status(C.step6_auto(t), "auto.temp_18_25") == "FAIL"
    loose = C.Targets(t_max=27.0)
    assert status(C.step6_auto(t, loose), "auto.temp_18_25") == "PASS"


def test_one_decimal_print_rounding_is_tolerated():
    t = tbl(rep(2, airT=23.0) + rep(1, airT=24.0, cool=1) + rep(40, airT=21.0, cool=1) +
            rep(1, airT=21.0, cool=0))
    assert status(C.step5_cooler(t), "cooler.thresholds") == "PASS"
    h = tbl(rep(2, rh=86.0) + rep(2, rh=85.0, hum=1) + rep(2, rh=89.9, hum=1) + rep(2, rh=90.0, hum=0))
    assert status(C.step6_auto(h), "relay.humidifier_85_90") == "PASS"
