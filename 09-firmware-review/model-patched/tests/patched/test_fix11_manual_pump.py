"""Proposal 11 (X4): repeated manual P/P<n> lines must not water without limit."""
from helpers import feed

PUMP = 23


def spam(b, prefix):
    for _ in range(5):
        feed(b, "P3\n")
        b.run(5000)  # pulse of 3 s ends, 2 s idle


def test_five_pulses_in_25_seconds(mode, mk_off, mk_on):
    b = (mk_off if mode == "off" else mk_on)(soil_raw=(1500, 1500))  # wet soil: AUTO would never water
    feed(b, "M\n" if mode == "on" else "")
    b.run(500)
    spam(b, "")
    n = len(b.rising_edges(PUMP))
    assert n == (5 if mode == "off" else 1)
    if mode == "on":
        assert "CMD,refused=pump gap 60 s" in b.lines()


def test_pulses_60_seconds_apart_are_accepted(mk_on):
    b = mk_on(soil_raw=(1500, 1500))
    feed(b, "M\n")
    for _ in range(3):
        feed(b, "P2\n")
        b.run(61000)
    assert len(b.rising_edges(PUMP)) == 3


def test_p0_always_works_and_first_pulse_is_not_delayed(mk_on):
    b = mk_on(soil_raw=(1500, 1500))
    feed(b, "M\nP10\n")
    b.run(1000)
    assert b.pin(PUMP) == 1
    feed(b, "P0\n")
    b.run(200)
    assert b.pin(PUMP) == 0
