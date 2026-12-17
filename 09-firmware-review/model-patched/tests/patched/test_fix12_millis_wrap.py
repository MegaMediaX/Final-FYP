"""Proposal 12 (X6): the CO2 warm-up must not restart when millis() wraps (49.7 days)."""
from control_sim import Board, Environment, Patches

WRAP = 2 ** 32


def board_near_wrap(patches):
    b = Board(Environment(co2=1800, dht=(88.0, 22.0), ds_temps=[22.0, 22.0], soil_raw=(2000, 2000)), dt_ms=100, patches=patches)
    b.run(200000)  # warm-up over, fans running on CO2
    assert b.fw.co2.warming_up is False
    b.fw.ms = WRAP - 50000  # jump the clock to 50 s before the wrap (arithmetic is mod 2^32 as in the C code)
    return b


def test_warmup_flag_after_the_wrap(mode):
    b = board_near_wrap(Patches.none() if mode == "off" else Patches.all())
    b.run(100000)
    assert b.fw.ms > WRAP
    assert b.fw.co2.warming_up is (mode == "off")  # original: warm-up starts again for 3 min


def test_fans_ignore_co2_after_wrap_only_in_original(mode):
    b = board_near_wrap(Patches.none() if mode == "off" else Patches.all())
    b.run(100000)
    b.env.co2 = 700  # CO2 recovered below the OFF level
    b.run(60000)
    assert b.fw.fan_reason == "-"
