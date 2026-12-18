"""RISK 4: the cooler can start about 1-2 s after boot (.ino line 382, pre-aged min-OFF timer).

The first real control tick is at 1.0 s (loop starts after delay(500), line 481) and the
DS18B20 value is ready 0.8 s after dsBegin, so the first tick that sees a valid T is at 2.0 s.
"""
from control_sim import Board, Environment

COOLER = 25


def hot(dt=10):
    return Board(Environment(dht=(88.0, 26.0), ds_temps=[26.0, 26.0], soil_raw=(2000, 2000)), dt_ms=dt)


def test_cooler_starts_about_one_to_two_seconds_after_boot():
    """Docstring only (review fix L5): the checked figure is about 2 s of millis() (first tick that sees a
    valid DS18B20 value); the assert window 1.0-2.5 s is deliberately loose. The name is kept so test ids stay stable."""
    b = hot()
    b.run(3000)
    rises = b.rising_edges(COOLER)
    assert len(rises) == 1
    assert 1000 <= rises[0] <= 2500
    assert rises[0] < 180000  # nowhere near the 3 min min-OFF the header promises (line 28)


def test_cooler_start_at_boot_uses_ds18b20_before_dht22_has_read():
    b = hot()
    b.run(1700)  # board clock is 500 ms at the end of setup(), so this is t = 2.2 s
    assert b.pin(COOLER) == 1
    assert b.fw.dht.sensor_ok is False  # DHT22 first read comes at 2.5 s
    assert b.fw.control_temp_c == 26.0


def test_pre_aged_timer_is_a_wrapped_uint32():
    b = hot()
    assert b.fw._cool_changed > 0xF0000000  # 0 - 180000 wraps (line 382)


def test_reboot_loop_cycles_the_cooler_faster_than_three_minutes():
    """S6: reset every 60 s with T > 24 C -> six ON edges in 5 min, OFF gaps of about 2 s."""
    b = hot(dt=50)
    for _ in range(5):
        b.run(60000)
        b.reset(down_ms=200)
    b.run(10000)
    rises = b.rising_edges(COOLER)
    falls = b.falling_edges(COOLER)
    assert len(rises) == 6
    off_gaps = [r - f for f, r in zip(falls, rises[1:])]
    assert len(off_gaps) == 5 and max(off_gaps) < 3000  # min-OFF is 180000 ms


def test_without_reset_min_off_time_is_honoured():
    """Contrast: after the first stop the cooler waits the full 3 min before restarting."""
    b = hot(dt=100)
    b.run(10000)
    b.env.dht, b.env.ds_temps = (88.0, 20.0), [20.0, 20.0]
    b.run(200000)
    assert b.pin(COOLER) == 0
    off_at = b.falling_edges(COOLER)[0]
    assert off_at - b.rising_edges(COOLER)[0] >= 180000  # min-ON honoured
    b.env.dht, b.env.ds_temps = (88.0, 26.0), [26.0, 26.0]
    b.run(300000)
    assert b.rising_edges(COOLER)[1] - off_at >= 180000


def test_cool_boot_no_cooler_when_temperature_is_below_threshold():
    b = Board(Environment(dht=(88.0, 22.0), ds_temps=[22.0, 22.0]), dt_ms=100)
    b.run(10000)
    assert b.rising_edges(COOLER) == []


def test_manual_c1_c0_bypass_min_times():
    b = hot(dt=100)
    b.fw.serial_write(b"C1\n")
    b.run(200)
    b.fw.serial_write(b"C0\n")
    b.run(200)
    b.fw.serial_write(b"C1\n")
    b.run(200)
    assert len(b.rising_edges(COOLER)) == 2  # on, off, on within 1 s
