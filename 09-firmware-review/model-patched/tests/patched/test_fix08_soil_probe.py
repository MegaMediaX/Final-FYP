"""Proposal 08 (X1): a probe out of soil / broken wire reads dry; the pump must not water forever."""
from control_sim.env import SOIL_IN_AIR

PUMP = 23
MIN = 60000


def test_probe_in_air_for_two_hours(mode, mk_off, mk_on):
    b = (mk_off if mode == "off" else mk_on)(soil_raw=SOIL_IN_AIR)
    b.run(120 * MIN)
    n = len(b.rising_edges(PUMP))
    if mode == "off":
        assert n >= 11  # every 10 min with no end
    else:
        assert n == 3  # three pulses, then blocked
        assert "WARN,pump_blocked=soil_not_rising" in b.lines()
        assert b.lines().count("WARN,pump_blocked=soil_not_rising") == 1


def test_real_watering_that_raises_the_reading_is_not_blocked(mk_on):
    """Soil rises 8 points per pulse and reaches 60 %: normal operation continues."""
    b = mk_on(soil_raw=(3500, 3500))
    seen = []
    for _ in range(6):
        b.run(10 * MIN + 1000)
        seen.append(b.fw.soil.moisture_pct)
        raw = b.env.soil_raw[0] - 250
        b.env.soil_raw = (raw, raw)
    assert len(b.rising_edges(PUMP)) >= 4
    assert "WARN,pump_blocked=soil_not_rising" not in b.lines()


def test_block_clears_when_soil_reads_wet_again(mk_on):
    b = mk_on(soil_raw=SOIL_IN_AIR)
    b.run(60 * MIN)
    assert len(b.rising_edges(PUMP)) == 3
    b.env.soil_raw = (1500, 1500)  # probe back in wet soil
    b.run(5 * MIN)
    b.env.soil_raw = SOIL_IN_AIR  # dry again later
    b.run(30 * MIN)
    assert len(b.rising_edges(PUMP)) > 3


def test_wet_soil_and_sensor_fault_never_pulse(mk_on):
    b = mk_on(soil_raw=(10, 10))  # raw < 50 = fault: already no pulse
    b.run(30 * MIN)
    assert b.rising_edges(PUMP) == []
