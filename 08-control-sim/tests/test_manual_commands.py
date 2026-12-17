"""Documented manual commands (header lines 35-40) and their echoes."""
import pytest

from control_sim import Board, Environment
from control_sim.cstr import atoi, to_cstr, toupper
from conftest import feed

HUM, FANS, PUMP, COOLER = 18, 19, 23, 25


@pytest.fixture
def b():
    bd = Board(Environment(dht=(88.0, 22.0), ds_temps=[22.0, 22.0], soil_raw=(2000, 2000)), dt_ms=100)
    bd.run(1000)
    return bd


@pytest.mark.parametrize("cmd,pin,level", [("F1", FANS, 1), ("H1", HUM, 1), ("C1", COOLER, 1), ("P", PUMP, 1)])
def test_on_commands(b, cmd, pin, level):
    feed(b, cmd + "\n")
    b.run(200)
    assert b.pin(pin) == level and b.fw.manual_mode
    assert "MODE,MANUAL,cmd=%s" % cmd in b.lines()


@pytest.mark.parametrize("on,off,pin", [("F1", "F0", FANS), ("H1", "H0", HUM), ("C1", "C0", COOLER)])
def test_off_commands(b, on, off, pin):
    feed(b, on + "\n" + off.lower() + "\n")
    b.run(200)
    assert b.pin(pin) == 0


def test_p_n_pulse_length_and_range(b):
    feed(b, "P3\n")
    b.run(2000)
    assert b.pin(PUMP) == 1
    b.run(2000)
    assert b.pin(PUMP) == 0
    feed(b, "P31\n")
    b.run(200)
    assert "CMD,unknown=P31" in b.lines()


def test_p0_stops_pump_and_p_while_running_does_not_restart(b):
    feed(b, "P\n")
    b.run(1000)
    feed(b, "P\n")  # already on: no-op
    b.run(200)
    feed(b, "P0\n")
    b.run(200)
    assert b.pin(PUMP) == 0
    assert len(b.rising_edges(PUMP)) == 1


def test_p_n_ignored_while_pump_on(b):
    feed(b, "P20\n")
    b.run(500)
    feed(b, "P1\n")
    b.run(3000)
    assert b.pin(PUMP) == 1  # still the 20 s pulse


def test_empty_lines_are_ignored(b):
    feed(b, "\n\r\n\r")
    b.run(200)
    assert b.fw.manual_mode is False


def test_helpers():
    assert toupper(ord("a")) == ord("A") and toupper(0xE9) == 0xE9 and toupper(ord("1")) == ord("1")
    assert to_cstr(b"AB\x00CD") == b"AB"
    assert atoi(b"  -12x") == -12 and atoi(b"+7") == 7 and atoi(b"abc") == 0 and atoi(b"") == 0
