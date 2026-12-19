"""Control rules and command safety of fyp_core.h (the sketch's own file), driven directly."""
import ctypes
import math

import pytest

NAN = math.nan
GOOD = dict(airT=22.0, rh=87.0, tavg=22.0, co2=700, warm=0, soil=70)


class Core:
    def __init__(self, lib, start=1000):
        self.lib, self.now = lib, start
        self.p = lib.fyp_new(start)
        self.cid = 0

    def args(self, over):
        v = {**GOOD, **over}
        return v["airT"], v["rh"], v["tavg"], v["co2"], v["warm"], v["soil"]

    def tick(self, seconds=0, **over):
        self.now = (self.now + int(seconds * 1000)) & 0xFFFFFFFF
        self.lib.fyp_tick(self.p, self.now, *self.args(over))
        bits = self.lib.fyp_state(self.p)
        return {n: bool(bits >> i & 1) for i, n in enumerate(["fan", "hum", "cool", "pump", "manual", "blocked"])}

    def cmd(self, target, action, number=0, **over):
        self.cid += 1
        result = ctypes.c_char_p()
        line = f"{self.cid},{target},{action},{number}".encode()
        self.lib.fyp_command(self.p, self.now, line, *self.args(over), ctypes.byref(result))
        return result.value.decode()


@pytest.fixture
def core(lib):
    return Core(lib)


def test_boot_has_everything_off_and_no_pump_or_cooler_at_once(core):
    state = core.tick(1, soil=20, airT=30.0)
    assert not state["pump"] and not state["cool"]


def test_cooler_waits_three_minutes_after_boot_and_has_hysteresis(core):
    assert not core.tick(179, airT=26.0)["cool"]
    assert core.tick(2, airT=26.0)["cool"]
    assert core.tick(200, airT=22.0)["cool"], "stays on between 21 and 24"
    assert not core.tick(1, airT=21.0)["cool"]


def test_cooler_uses_ds18b20_when_dht_is_lost_and_stops_when_both_are(core):
    assert core.tick(200, airT=NAN, rh=NAN, tavg=26.0)["cool"]
    assert not core.tick(1, airT=NAN, rh=NAN, tavg=NAN)["cool"]


def test_fans_follow_co2_but_ignore_it_during_warm_up(core):
    assert not core.tick(1, co2=1500, warm=1)["fan"]
    assert core.tick(31, co2=1500)["fan"]
    assert core.tick(31, co2=900)["fan"], "above the 800 ppm OFF limit"
    assert not core.tick(31, co2=700)["fan"]


def test_fans_on_high_humidity_and_humidifier_on_low(core):
    state = core.tick(31, rh=96.0)
    assert state["fan"] and not state["hum"]
    assert core.tick(31, rh=80.0)["hum"]
    assert not core.tick(1, rh=NAN)["hum"], "no reading: off at once"


def test_pump_pulses_then_locks_out_then_blocks_a_dry_probe(core):
    assert core.tick(601, soil=20)["pump"]
    assert not core.tick(5, soil=20)["pump"], "5 s pulse"
    assert not core.tick(500, soil=20)["pump"], "10 min lockout"
    assert core.tick(100, soil=20)["pump"]
    core.tick(5, soil=20)
    assert core.tick(600, soil=20)["pump"], "second pulse without a rise is still allowed"
    core.tick(5, soil=20)
    state = core.tick(600, soil=20)
    assert state["blocked"] and not state["pump"]
    assert not core.tick(1, soil=75)["blocked"], "a wet reading clears the block"


def test_commands_need_manual_mode(core):
    assert core.cmd("fan", "on") == "not_manual"
    assert core.cmd("mode", "manual", 300) == "ok"
    assert core.cmd("fan", "on") == "ok"
    assert core.tick(1)["fan"]


@pytest.mark.parametrize("target,action,number", [
    ("mode", "manual", 29), ("mode", "manual", 901), ("mode", "manual", -5), ("mode", "boom", 0),
    ("pump", "pulse", 0), ("pump", "pulse", 31), ("pump", "on", 0), ("fan", "pulse", 1), ("led", "on", 0),
])
def test_out_of_range_commands_are_refused_by_the_board(core, target, action, number):
    core.cmd("mode", "manual", 300)
    assert core.cmd(target, action, number) == "bad_command"
    assert not core.tick(1)["pump"]


@pytest.mark.parametrize("target,over,expected", [
    ("cool", dict(airT=NAN, tavg=NAN), "no_sensor"), ("cool", dict(airT=17.0), "too_cold"),
    ("hum", dict(rh=NAN), "no_sensor"), ("hum", dict(rh=98.0), "too_wet"),
])
def test_unsafe_switch_on_is_refused(core, target, over, expected):
    core.tick(200)
    core.cmd("mode", "manual", 900)
    assert core.cmd(target, "on", **over) == expected


def test_manual_cooler_respects_minimum_off_time_and_off_is_never_refused(core):
    core.cmd("mode", "manual", 900)
    assert core.cmd("cool", "on") == "min_off_time", "just booted"
    core.tick(181)
    core.lib.fyp_link_ok(core.p, core.now)
    core.cmd("mode", "manual", 900)
    assert core.cmd("cool", "on") == "ok"
    assert core.cmd("cool", "off") == "ok"
    assert core.cmd("cool", "on") == "min_off_time"


def test_manual_cutoffs_stay_active(core):
    core.tick(200)
    core.cmd("mode", "manual", 900)
    core.cmd("cool", "on")
    core.cmd("hum", "on")
    state = core.tick(1, airT=NAN, tavg=NAN, rh=NAN)
    assert state["manual"] and not state["cool"] and not state["hum"]


def test_manual_pump_gap_budget_and_busy(core):
    def wait(seconds):  # keep the network-started MANUAL alive, as a connected server would
        for _ in range(seconds):
            core.lib.fyp_link_ok(core.p, core.now)
            core.tick(1)

    core.cmd("mode", "manual", 900)
    assert core.cmd("pump", "pulse", 30, soil=96) == "too_wet"
    assert core.cmd("pump", "pulse", 30, soil=-1) == "no_sensor"
    assert core.cmd("pump", "pulse", 30) == "ok"
    assert core.cmd("pump", "pulse", 5) == "pump_busy"
    wait(30)
    assert core.cmd("pump", "pulse", 5) == "pump_gap"
    wait(61)
    assert core.cmd("pump", "pulse", 30) == "ok"
    wait(91)
    assert core.cmd("pump", "pulse", 1) == "pump_budget"


def test_manual_ends_on_timeout_and_stops_the_pump(core):
    core.cmd("mode", "manual", 30)
    core.tick(25)
    core.cmd("pump", "pulse", 30)
    state = core.tick(6)
    assert not state["manual"] and not state["pump"]


def test_manual_from_the_network_ends_when_the_link_is_lost(core):
    core.cmd("mode", "manual", 900)
    assert core.tick(59)["manual"]
    assert not core.tick(2)["manual"]


def test_rules_survive_millis_wrap(lib):
    core = Core(lib, start=0xFFFFFFFF - 100_000)
    assert not core.tick(100, airT=26.0)["cool"]
    assert core.tick(81, airT=26.0)["cool"]
    core.cmd("mode", "manual", 60)
    assert core.tick(59)["manual"]
    assert not core.tick(2)["manual"]


@pytest.mark.parametrize("text", [
    b"t_cool_on:99", b"t_cool_on:21", b"nope:1", b"t_cool_on", b"t_cool_on:abc", b"t_cool_on:23,t_cool_off:22",
    b"t_cool_on:23,co2_fan_on:99999",
])
def test_bad_set_points_change_nothing(core, text):
    assert core.lib.fyp_set_setpoints(core.p, text) == 0
    values, name = {}, ctypes.c_char_p()
    for i in range(32):
        value = core.lib.fyp_setpoint(core.p, i, ctypes.byref(name))
        if name.value:
            values[name.value.decode()] = value
    assert values["t_cool_on"] == 24


def test_good_set_points_change_the_rules(core):
    assert core.lib.fyp_set_setpoints(core.p, b"t_cool_on:20,t_cool_off:18") == 1
    assert core.tick(200, airT=21.0)["cool"]


@pytest.mark.parametrize("line", [b"", b"x,fan,on,0", b"1,fan,on", b"1,fanfanfan,on,0", b"1,fan,on,0x",
                                  b"0,fan,on,0", b"1,,on,0"])
def test_malformed_command_lines_are_ignored(core, line):
    result = ctypes.c_char_p()
    assert core.lib.fyp_command(core.p, core.now, line, *core.args({}), ctypes.byref(result)) == 0
    assert result.value == b"bad_command"


def test_python_and_board_limits_match(core):
    import validate
    name = ctypes.c_char_p()
    board = {}
    for i in range(len(validate.LIMITS)):
        value = core.lib.fyp_setpoint(core.p, i, ctypes.byref(name))
        board[name.value.decode()] = value
    assert board == validate.DEFAULT_SETPOINTS
    for key, (low, high) in validate.LIMITS.items():
        for value, ok in ((low - 1, 0), (high + 1, 0)):
            assert core.lib.fyp_set_setpoints(core.p, f"{key}:{value}".encode()) == ok, (key, value)
