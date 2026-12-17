"""Proposal 01 (R1): unknown lines and stray commands must not silently freeze the chamber.
Each risk test runs on the original behaviour (`off`, shows the risk) and the patched one (`on`, risk gone)."""
import pytest

from helpers import feed

HUM, FANS, PUMP, COOLER = 18, 19, 23, 25


def hot(mk, **kw):
    b = mk(dht=(88.0, 26.0), ds_temps=[26.0, 26.0], **kw)
    b.run(190000)  # past the boot min-OFF, so the cooler is ON in both modes
    assert b.pin(COOLER) == 1
    return b


def test_h0_in_auto_mode(mode, mk_off, mk_on):
    """S1 first half: a lone H0 used to freeze everything."""
    b = (mk_off if mode == "off" else mk_on)(dht=(70.0, 22.0))
    b.run(1000)
    feed(b, "H0\n")
    b.run(60000)
    if mode == "off":
        assert b.fw.manual_mode is True and b.pin(HUM) == 0  # humidifier rule frozen at RH 70
    else:
        assert b.fw.manual_mode is False and b.pin(HUM) == 1  # AUTO keeps working
        assert "CMD,ignored=H0 (send M first)" in b.lines()


@pytest.mark.parametrize("line", ["x", "hello", "H", "P99", "\x01\x02\x03"])
def test_unknown_or_noise_line_does_not_change_mode(line, mk_on, mk_off):
    off, on = mk_off(), mk_on()
    for b in (off, on):
        b.run(1000)
        feed(b, line + "\n")
        b.run(2000)
    assert off.fw.manual_mode is True
    assert on.fw.manual_mode is False


def test_s1_cooler_stays_on_when_both_air_sensors_fail_in_manual(mode, mk_off, mk_on):
    """S1: operator sends the commands, then both temperature sources fail. Patched: cooler is cut off anyway."""
    mk = mk_off if mode == "off" else mk_on
    b = hot(mk)
    feed(b, "M\nH0\n" if mode == "on" else "H0\n")
    b.run(1000)
    assert b.fw.manual_mode is True
    b.env.all_air_sensors_err()
    b.run(300000)
    assert b.fw.dht.sensor_ok is False and b.fw.ds.sensor_ok is False
    assert b.pin(COOLER) == (1 if mode == "off" else 0)


def test_manual_cooler_cutoff_does_not_trigger_with_one_sensor_left(mk_on):
    b = hot(mk_on)
    feed(b, "M\n")
    b.run(500)
    b.env.dht = None  # DHT22 lost, DS18B20 still there
    b.run(120000)
    assert b.fw.manual_mode is True and b.pin(COOLER) == 1


def test_m_command_enters_manual_and_says_so(mk_on):
    b = mk_on()
    b.run(1000)
    feed(b, "M\n")
    b.run(200)
    assert b.fw.manual_mode is True
    assert "MODE,MANUAL" in b.lines()


def test_a_always_returns_to_auto(mk_on):
    b = mk_on()
    feed(b, "M\nF1\n")
    b.run(500)
    assert b.fw.manual_mode
    feed(b, "a\n")
    b.run(200)
    assert b.fw.manual_mode is False and "MODE,AUTO" in b.lines()


def test_manual_mode_times_out_after_15_minutes(mode, mk_off, mk_on):
    mk = mk_off if mode == "off" else mk_on
    b = mk(dht=(70.0, 22.0))
    feed(b, "M\nF1\n" if mode == "on" else "F1\n")
    b.run(1000)
    assert b.pin(FANS) == 1 and b.fw.manual_mode
    b.run(14 * 60000)
    assert b.fw.manual_mode is True  # not yet 15 min
    b.run(2 * 60000)
    if mode == "off":
        assert b.fw.manual_mode is True and b.pin(HUM) == 0  # never returns
    else:
        assert b.fw.manual_mode is False
        assert "MODE,AUTO,reason=manual-timeout" in b.lines()
        assert b.pin(HUM) == 1  # AUTO rules are running again


def test_accepted_command_restarts_the_manual_timeout(mk_on):
    b = mk_on()
    feed(b, "M\n")
    b.run(10 * 60000)
    feed(b, "F1\n")
    b.run(10 * 60000)  # 20 min after M, 10 after the last command
    assert b.fw.manual_mode is True
    b.run(6 * 60000)
    assert b.fw.manual_mode is False


def test_unknown_line_in_manual_does_not_extend_the_timeout(mk_on):
    b = mk_on()
    feed(b, "M\n")
    b.run(10 * 60000)
    feed(b, "zzz\n")
    b.run(6 * 60000)
    assert b.fw.manual_mode is False


@pytest.mark.parametrize("cmd,pin", [("F1", FANS), ("H1", HUM), ("P", PUMP)])
def test_commands_work_after_m_and_are_ignored_before(cmd, pin, mk_on):
    b = mk_on(dht=(88.0, 22.0))
    b.run(1000)
    feed(b, cmd + "\n")
    b.run(300)
    assert b.pin(pin) == 0
    feed(b, "M\n" + cmd + "\n")
    b.run(300)
    assert b.pin(pin) == 1
    assert "MODE,MANUAL,cmd=%s" % cmd in b.lines()


def test_manual_c1_and_c0_still_work_with_sensors_present(mk_on):
    b = mk_on(dht=(88.0, 22.0))
    b.run(3000)
    feed(b, "M\nC1F\n")
    b.run(300)
    assert b.pin(COOLER) == 1
    feed(b, "C0F\n")
    b.run(300)
    assert b.pin(COOLER) == 0


def test_pump_pulse_still_ends_in_manual(mk_on):
    b = mk_on()
    feed(b, "M\nP\n")
    b.run(500)
    assert b.pin(PUMP) == 1
    b.run(6000)
    assert b.pin(PUMP) == 0
