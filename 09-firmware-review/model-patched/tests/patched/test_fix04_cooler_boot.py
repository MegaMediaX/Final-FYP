"""Proposal 04 (R4): the cooler min-OFF time of 3 min also applies from boot."""
from helpers import feed

COOLER = 25


def hot(mk, dt=100):
    return mk(dht=(88.0, 26.0), ds_temps=[26.0, 26.0], dt_ms=dt)


def test_first_start_after_boot(mode, mk_off, mk_on):
    b = hot(mk_off if mode == "off" else mk_on)
    b.run(10000)
    if mode == "off":
        assert b.rising_edges(COOLER)[0] < 2500
    else:
        assert b.rising_edges(COOLER) == []
        b.run(180000)
        first = b.rising_edges(COOLER)[0]
        assert 180000 <= first < 190000  # 3 min after boot, next control tick


def test_s6_reboot_loop(mode, mk_off, mk_on):
    """Reset every 60 s with T > 24 C: original cycles 6 times in 5 min, patched never starts."""
    b = hot(mk_off if mode == "off" else mk_on, dt=50)
    for _ in range(5):
        b.run(60000)
        b.reset(down_ms=200)
    b.run(10000)
    assert len(b.rising_edges(COOLER)) == (6 if mode == "off" else 0)


def test_reset_while_cooler_on_waits_three_minutes_before_next_start(mk_on):
    b = hot(mk_on)
    b.run(200000)
    assert b.pin(COOLER) == 1
    b.reset(down_ms=200)
    t_reset = b.abs_ms  # time of the new boot
    b.run(300000)
    again = [t for t in b.rising_edges(COOLER) if t > t_reset][0]
    assert again - t_reset >= 180000


def test_normal_cooling_cycle_unchanged_after_the_first_three_minutes(mk_off, mk_on):
    off, on = hot(mk_off), hot(mk_on)
    for b in (off, on):
        b.run(200000)
        b.env.dht, b.env.ds_temps = (88.0, 20.0), [20.0, 20.0]
        b.run(200000)
        assert b.pin(COOLER) == 0
        b.env.dht, b.env.ds_temps = (88.0, 26.0), [26.0, 26.0]
        b.run(200000)
        assert b.pin(COOLER) == 1


def test_err_cutoff_still_immediate(mk_on):
    b = hot(mk_on)
    b.run(200000)
    assert b.pin(COOLER) == 1
    b.env.all_air_sensors_err()
    b.run(60000)
    assert b.pin(COOLER) == 0


def test_manual_c1_right_after_boot_still_works(mk_on):
    b = hot(mk_on)
    b.run(3000)  # sensors have reported once
    feed(b, "M\nC1F\n")
    b.run(300)
    assert b.pin(COOLER) == 1  # bench test: C1F forces (plain C1 now respects the 3 min, proposal 10)


def test_side_effect_manual_c1_in_the_first_second_is_cut_by_the_no_sensor_rule(mk_on):
    """Documented side effect of proposal 01: before the first sensor reading (about 1.3 s) there is no
    air temperature, so the MANUAL cooler cutoff switches C1 off again. Wait 2 s after boot."""
    b = hot(mk_on)
    b.run(200)
    feed(b, "M\nC1F\n")
    b.run(300)
    assert b.pin(COOLER) == 0
