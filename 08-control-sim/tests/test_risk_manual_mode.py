"""RISK 1: any line that is not exactly "A" silently enters MANUAL (.ino lines 449-450, 462)."""
import pytest

from control_sim import Board, Environment
from control_sim.env import SOIL_IN_AIR
from conftest import feed

COOLER, HUM = 25, 18


def last_ctrl(board):
    return [s for s in board.lines() if s.startswith("CTRL,")][-1]


def cooling_board(dt=100):
    b = Board(Environment(dht=(88.0, 26.0), ds_temps=[26.0, 26.0], soil_raw=(2000, 2000)), dt_ms=dt)
    b.run(4000)
    assert b.pin(COOLER) == 1
    return b


def test_h0_humidifier_off_enters_manual_mode_and_freezes_the_cooler():
    """S1: H0 only means 'humidifier off' but switches the whole board to MANUAL.
    With DHT22 and both DS18B20 lost afterwards, the cooler stays ON (no ERR cutoff in MANUAL)."""
    b = cooling_board()
    feed(b, "H0\n")
    b.run(1000)
    b.env.all_air_sensors_err()
    b.run(300000)  # 5 min, far longer than the ~20 s the sensors need to report ERR
    assert b.fw.manual_mode is True
    assert b.pin(COOLER) == 1
    assert "mode=MANUAL" in last_ctrl(b)
    assert b.fw.dht.sensor_ok is False and b.fw.ds.sensor_ok is False


def test_same_sensor_loss_in_auto_switches_the_cooler_off():
    """Counterfactual for S1: without the H0 line the cooler is cut off."""
    b = cooling_board()
    b.env.all_air_sensors_err()
    b.run(60000)
    assert b.fw.manual_mode is False
    assert b.pin(COOLER) == 0


def test_stray_x_line_enters_manual_but_reports_only_unknown_command():
    """S2: 'x' is not a command, yet manualMode is already set when 'unknown' is printed."""
    b = Board(Environment(dht=(88.0, 22.0), ds_temps=[22.0, 22.0]), dt_ms=100)
    b.run(1000)
    feed(b, "x\n")
    b.run(5000)
    lines = b.lines()
    assert "CMD,unknown=X" in lines
    assert not any(s.startswith("MODE,MANUAL") for s in lines)  # operator never sees a mode message
    assert b.fw.manual_mode is True
    assert "mode=MANUAL" in last_ctrl(b)


def test_line_noise_enters_manual_mode():
    """Binary garbage terminated by a line end (e.g. a glitch on the USB-UART) is enough."""
    b = Board(Environment(dht=(88.0, 22.0), ds_temps=[22.0, 22.0]), dt_ms=100)
    b.run(1000)
    b.fw.serial_write(b"\x07\xfe\xff\x80\n")
    b.run(1000)
    assert b.fw.manual_mode is True


def test_manual_mode_freezes_humidifier_rule_while_humidity_is_low():
    b = Board(Environment(dht=(70.0, 22.0), ds_temps=[22.0, 22.0]), dt_ms=100)
    b.run(1000)
    feed(b, "x\n")
    b.run(120000)
    assert b.pin(HUM) == 0  # AUTO would have switched it on (RH 70 < 85)


def test_auto_would_have_switched_the_humidifier_on():
    b = Board(Environment(dht=(70.0, 22.0), ds_temps=[22.0, 22.0]), dt_ms=100)
    b.run(10000)
    assert b.pin(HUM) == 1


def test_noise_without_line_end_corrupts_the_next_a_command():
    """Pending noise is glued in front of the next command, so a following 'A' is NOT 'A'."""
    b = Board(Environment(dht=(88.0, 22.0), ds_temps=[22.0, 22.0]), dt_ms=100)
    b.run(1000)
    feed(b, "q\n")
    b.run(100)
    assert b.fw.manual_mode
    b.fw.serial_write(b"\x01\x02")  # noise, no line end yet
    feed(b, "A\n")
    b.run(100)
    assert b.fw.manual_mode is True
    assert any(s.startswith("CMD,unknown=") for s in b.lines())


@pytest.mark.parametrize("text", ["A ", " A", "AA", "AUTO"])
def test_only_exact_a_returns_to_auto(text):
    b = Board(Environment(dht=(88.0, 22.0), ds_temps=[22.0, 22.0]), dt_ms=100)
    feed(b, "F1\n")
    b.run(100)
    feed(b, text + "\n")
    b.run(100)
    assert b.fw.manual_mode is True


def test_lowercase_a_and_crlf_return_to_auto():
    b = Board(Environment(dht=(88.0, 22.0), ds_temps=[22.0, 22.0]), dt_ms=100)
    feed(b, "F1\n")
    b.run(100)
    feed(b, "a\r\n")
    b.run(100)
    assert b.fw.manual_mode is False
    assert "MODE,AUTO" in b.lines()


def test_nul_byte_truncates_the_command_so_a_followed_by_junk_is_auto():
    """C string semantics: 'A\\0junk' compares equal to 'A' (strcmp stops at NUL)."""
    b = Board(Environment(dht=(88.0, 22.0), ds_temps=[22.0, 22.0]), dt_ms=100)
    feed(b, "F1\n")
    b.run(100)
    b.fw.serial_write(b"A\x00junk\n")
    b.run(100)
    assert b.fw.manual_mode is False


def test_overlong_line_is_truncated_to_seven_characters():
    """S8: char buf[8] keeps 7 chars; 'P0000100' becomes 'P000010' = a valid 10 s pulse."""
    b = Board(Environment(dht=(88.0, 22.0), ds_temps=[22.0, 22.0], soil_raw=(2000, 2000)), dt_ms=100)
    b.run(1000)
    feed(b, "P0000100\n")  # intended: 100 s (rejected as >30), truncated: 10 s accepted
    b.run(100)
    assert b.pin(23) == 1
    b.run(9000)
    assert b.pin(23) == 1
    b.run(2000)
    assert b.pin(23) == 0
    assert "MODE,MANUAL,cmd=P000010" in b.lines()


def test_overlong_unknown_line_is_reported_truncated():
    b = Board(Environment(dht=(88.0, 22.0), ds_temps=[22.0, 22.0]), dt_ms=100)
    feed(b, "abcdefghijk\n")
    b.run(100)
    assert "CMD,unknown=ABCDEFG" in b.lines()


def test_manual_mode_still_times_the_pump_pulse():
    """Line 409 runs before the manual return: pulses end even in MANUAL."""
    b = Board(Environment(dht=(88.0, 22.0), ds_temps=[22.0, 22.0], soil_raw=(2000, 2000)), dt_ms=100)
    feed(b, "P\n")
    b.run(500)
    assert b.pin(23) == 1 and b.fw.manual_mode
    b.run(6000)
    assert b.pin(23) == 0


def test_p0_in_manual_with_dry_soil_keeps_pump_off():
    b = Board(Environment(soil_raw=SOIL_IN_AIR), dt_ms=100)
    feed(b, "P0\n")
    b.run(100)
    assert b.pin(23) == 0 and b.fw.manual_mode
