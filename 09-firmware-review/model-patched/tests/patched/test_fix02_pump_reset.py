"""Proposal 02 (R2): the 10 min pump lockout also applies after a reset."""
from control_sim.env import SOIL_IN_AIR
from helpers import feed

PUMP = 23


def dry(mk):
    return mk(dht=(88.0, 22.0), ds_temps=[22.0, 22.0], soil_raw=SOIL_IN_AIR)


def test_s3_reset_loop_pulses(mode, mk_off, mk_on):
    b = dry(mk_off if mode == "off" else mk_on)
    b.run(30000)
    for _ in range(3):
        b.reset(down_ms=200)
        b.run(30000)
    assert len(b.rising_edges(PUMP)) == (4 if mode == "off" else 0)


def test_no_pulse_in_first_ten_minutes_after_boot_then_normal_cycle(mk_on):
    b = dry(mk_on)
    b.run(9 * 60000)
    assert b.rising_edges(PUMP) == []
    b.run(2 * 60000)
    assert len(b.rising_edges(PUMP)) == 1  # first AUTO pulse after the lockout from boot
    b.run(25 * 60000)
    rises = b.rising_edges(PUMP)
    assert all(b2 - a >= 600000 for a, b2 in zip(rises, rises[1:]))
    assert len(rises) == 3  # minutes 10, 20, 30 in a 36 min run


def test_pulses_spaced_ten_minutes_without_reset_are_unchanged_in_count_per_time(mk_off, mk_on):
    """Normal running (no resets): same pulse cadence after the first 10 min, only the first pulse moves."""
    off, on = dry(mk_off), dry(mk_on)
    off.run(26 * 60000)
    on.run(26 * 60000)
    assert len(off.rising_edges(PUMP)) == 3 and len(on.rising_edges(PUMP)) == 2  # t=0,10,20 min vs t=10,20 min
    assert on.rising_edges(PUMP)[0] >= 600000


def test_reset_every_9_minutes_never_waters_automatically(mk_on):
    b = dry(mk_on)
    for _ in range(4):
        b.run(9 * 60000)
        b.reset(down_ms=200)
    assert b.rising_edges(PUMP) == []


def test_manual_pump_command_is_still_available_right_after_boot(mk_on):
    b = dry(mk_on)
    b.run(500)
    feed(b, "M\nP3\n")
    b.run(500)
    assert b.pin(PUMP) == 1
    b.run(3500)
    assert b.pin(PUMP) == 0


def test_wet_soil_never_pulses(mk_on):
    b = mk_on(soil_raw=(2000, 2000))
    b.run(30 * 60000)
    assert b.rising_edges(PUMP) == []
