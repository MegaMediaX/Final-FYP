"""RISK 3: sensor-ERR cutoff happens only when BOTH redundant sensors fail
(.ino line 421 fans: CO2 + RH, line 430 cooler: DHT22 + DS18B20; header line 30 claims more)."""
from control_sim import Board, Environment

HUM, FANS, PUMP, COOLER = 18, 19, 23, 25
LONG = 190000  # past the 3 min CO2 warm-up (line 256)


def mk(**kw):
    base = dict(dht=(88.0, 22.0), ds_temps=[22.0, 22.0], soil_raw=(2000, 2000), co2=600)
    base.update(kw)
    return Board(Environment(**base), dt_ms=100)


# ---- fans (CO2 and RH are redundant for the fan rule)
def test_co2_err_alone_fans_keep_following_rh():
    """S4: CO2 lost, RH 97 %: fans run on RH alone, no cutoff; RH normal: fans off."""
    b = mk(co2=None, dht=(97.0, 22.0))
    b.run(60000)
    assert b.fw.co2.sensor_ok is False
    assert b.pin(FANS) == 1
    b.env.dht = (80.0, 22.0)
    b.run(60000)
    assert b.pin(FANS) == 0


def test_co2_err_alone_does_not_switch_off_the_fans_via_the_err_path():
    b = mk(co2=None, dht=(97.0, 22.0))
    b.run(30000)
    assert b.fw.fan_on is True and b.fw.fan_reason == "RH"


def test_co2_lost_while_co2_high_fans_stop_with_co2_still_high():
    """CO2-driven ventilation ends silently when only the CO2 sensor fails."""
    b = mk(co2=1500)
    b.run(LONG)
    assert b.pin(FANS) == 1 and b.fw.fan_reason == "CO2"
    b.env.co2 = None  # the real CO2 is still 1500 ppm but nobody can see it
    b.run(60000)
    assert b.fw.co2.sensor_ok is False
    assert b.pin(FANS) == 0


def test_dht_err_alone_fans_keep_following_co2():
    b = mk(co2=1500, dht=None)
    b.run(LONG)
    assert b.fw.dht.sensor_ok is False
    assert b.pin(FANS) == 1


def test_both_fan_inputs_lost_forces_fans_off_before_the_30s_min_time():
    b = mk(dht=(97.0, 22.0))
    b.run(6000)
    assert b.pin(FANS) == 1
    on_at = b.rising_edges(FANS)[0]
    b.env.dht = None
    b.env.co2 = None
    b.run(40000)
    off_at = b.falling_edges(FANS)[0]
    assert off_at - on_at < 30000  # force=true bypasses FAN_HUM_MIN_SWITCH_MS
    assert b.fw.dht.sensor_ok is False and b.fw.co2.sensor_ok is False


def test_co2_is_ignored_during_warmup():
    b = mk(co2=1800)
    b.run(150000)
    assert b.fw.co2.warming_up is True
    assert b.pin(FANS) == 0
    b.run(40000)
    assert b.pin(FANS) == 1


# ---- cooler (DHT22 and DS18B20 are redundant for the cooler rule)
def test_dht_err_alone_cooler_runs_on_ds18b20():
    """S5."""
    b = mk(dht=None, ds_temps=[26.0, 26.0])
    b.run(20000)
    assert b.fw.dht.sensor_ok is False
    assert b.pin(COOLER) == 1
    assert b.fw.control_temp_c == 26.0


def test_ds_err_alone_cooler_follows_dht():
    b = mk(dht=(88.0, 26.0), ds_temps=[None, None])
    b.run(20000)
    assert b.fw.ds.sensor_ok is False
    assert b.pin(COOLER) == 1


def test_one_ds_probe_lost_average_uses_the_other():
    b = mk(dht=None, ds_temps=[26.0, None])
    b.run(20000)
    assert b.fw.ds.valid_count == 1
    assert b.pin(COOLER) == 1


def test_both_temperature_sources_lost_forces_cooler_off_despite_min_on_time():
    b = mk(dht=(88.0, 26.0), ds_temps=[26.0, 26.0])
    b.run(8000)
    assert b.pin(COOLER) == 1
    on_at = b.rising_edges(COOLER)[0]
    b.env.all_air_sensors_err()
    b.run(40000)
    assert b.pin(COOLER) == 0
    assert b.falling_edges(COOLER)[-1] - on_at < 180000  # force bypasses COOLER_MIN_ON_MS


# ---- single-sensor devices do cut off
def test_humidifier_cuts_off_when_its_only_sensor_fails():
    b = mk(dht=(70.0, 22.0))
    b.run(8000)
    assert b.pin(HUM) == 1
    b.env.dht = None
    b.run(40000)
    assert b.pin(HUM) == 0


def test_pump_never_starts_with_soil_err_but_active_pulse_finishes():
    b = mk(soil_raw=(10, 20))  # both below SOIL_FAULT_RAW=50
    b.run(30000)
    assert b.fw.soil.sensor_ok is False
    assert b.fw.soil.moisture_pct == -1
    assert b.rising_edges(PUMP) == []


def test_one_soil_probe_fault_uses_the_other_probe():
    b = mk(soil_raw=(10, 4095))
    b.run(5000)
    assert b.fw.soil.valid_count == 1
    assert b.fw.soil.moisture_pct == 0
    assert len(b.rising_edges(PUMP)) == 1
