"""Sensor module behaviour that the control rules depend on (.ino lines 47-329)."""
import math

import pytest

from control_sim import Board, Environment
from control_sim.sensors import soil_raw_to_percent, u32


def mk(**kw):
    base = dict(dht=(88.0, 22.0), ds_temps=[22.0, 22.0], soil_raw=(2000, 2000), co2=600)
    base.update(kw)
    return Board(Environment(**base), dt_ms=100)


def test_u32_wraps():
    assert u32(-1) == 0xFFFFFFFF and u32(5) == 5


@pytest.mark.parametrize("t,valid", [(85.0, False), (-127.0, False), (130.0, False), (-60.0, False), (20.0, True)])
def test_ds_validity(t, valid):
    b = mk(ds_temps=[t, t])
    b.run(3000)
    assert b.fw.ds.sensor_ok is valid


def test_ds_rescan_after_all_probes_lost_and_recover():
    b = mk(ds_temps=[22.0, 22.0])
    b.run(8000)
    b.env.ds_temps = [None, None]
    b.run(8000)
    assert b.fw.ds.probe_count == 0 and math.isnan(b.fw.ds.container_c)
    b.env.ds_temps = [23.0, 23.0]
    b.run(30000)  # rescan every 10 s
    assert b.fw.ds.sensor_ok and b.fw.ds.container_c == 23.0


def test_ds_without_probes_at_boot():
    b = mk(ds_temps=[])
    b.run(12000)
    assert b.fw.ds.sensor_ok is False
    assert "DS18B20 probes found: 0 (expected 2)" in b.lines()


@pytest.mark.parametrize("dht", [(101.0, 20.0), (50.0, 90.0), (50.0, -50.0), (-1.0, 20.0)])
def test_dht_out_of_range_never_becomes_ok(dht):
    b = mk(dht=dht)
    b.run(30000)
    assert b.fw.dht.sensor_ok is False


def test_dht_needs_three_failures_before_err():
    b = mk()
    b.run(4000)
    assert b.fw.dht.sensor_ok
    b.env.dht = None
    b.run(6000)  # one failed read
    assert b.fw.dht.sensor_ok is True
    b.run(10000)  # three failed reads in total
    assert b.fw.dht.sensor_ok is False and math.isnan(b.fw.dht.air_rh)


def test_soil_percent_mapping_and_clamp():
    assert soil_raw_to_percent(0, 4095) == 0
    assert soil_raw_to_percent(0, 1331) == 100
    assert soil_raw_to_percent(0, 1000) == 100
    assert soil_raw_to_percent(1, 1734) == 100
    assert soil_raw_to_percent(0, 5000) == 0


def test_soil_reads_every_minute_only():
    b = mk(soil_raw=(2000, 2000))
    b.run(5000)
    first = b.fw.soil.moisture_pct
    b.env.soil_raw = (4095, 4095)
    b.run(30000)
    assert b.fw.soil.moisture_pct == first
    b.run(40000)
    assert b.fw.soil.moisture_pct == 0


def test_co2_failures_and_bad_values():
    b = mk(co2=600)
    b.run(8000)
    assert b.fw.co2.sensor_ok and b.fw.co2.ppm == 600
    b.env.co2 = 20000  # out of the 0..10000 range -> counts as failure
    b.run(30000)
    assert b.fw.co2.sensor_ok is False and b.fw.co2.ppm == -1
    b.env.co2 = 700
    b.run(10000)
    assert b.fw.co2.sensor_ok and b.fw.co2.ppm == 700


def test_co2_no_reply_times_out():
    b = mk(co2=None)
    b.run(30000)
    assert b.fw.co2.sensor_ok is False


def test_co2_warmup_flag_clears_after_three_minutes():
    b = mk()
    b.run(170000)
    assert b.fw.co2.warming_up is True
    b.run(20000)
    assert b.fw.co2.warming_up is False
