"""S7: normal-operation thresholds and hysteresis (header lines 25-30, constants lines 341-355)."""
from control_sim import Board, Environment
from control_sim import firmware as fwm

HUM, FANS, PUMP, COOLER = 18, 19, 23, 25


def mk(**kw):
    base = dict(dht=(88.0, 22.0), ds_temps=[22.0, 22.0], soil_raw=(2000, 2000), co2=600)
    base.update(kw)
    return Board(Environment(**base), dt_ms=100)


def test_constants_match_the_header_table():
    assert (fwm.CO2_FAN_ON_PPM, fwm.CO2_FAN_OFF_PPM) == (1000, 800)
    assert (fwm.RH_FAN_ON_PCT, fwm.RH_FAN_OFF_PCT) == (95.0, 90.0)
    assert (fwm.RH_HUM_ON_PCT, fwm.RH_HUM_OFF_PCT) == (85.0, 90.0)
    assert (fwm.T_COOL_ON_C, fwm.T_COOL_OFF_C) == (24.0, 21.0)
    assert fwm.SOIL_PUMP_ON_PCT == 60 and fwm.PUMP_PULSE_MS == 5000 and fwm.PUMP_LOCKOUT_MS == 600000


def test_humidifier_hysteresis():
    b = mk(dht=(84.0, 22.0))
    b.run(8000)
    assert b.pin(HUM) == 1
    b.env.dht = (89.0, 22.0)  # inside the band: stays on
    b.run(40000)
    assert b.pin(HUM) == 1
    b.env.dht = (90.0, 22.0)  # at/above 90: off
    b.run(40000)
    assert b.pin(HUM) == 0
    b.env.dht = (86.0, 22.0)  # inside the band: stays off
    b.run(40000)
    assert b.pin(HUM) == 0


def test_humidifier_respects_30s_min_switch_time():
    b = mk(dht=(80.0, 22.0))
    b.run(8000)
    on_at = b.rising_edges(HUM)[0]
    b.env.dht = (95.0, 22.0)
    b.run(60000)
    assert b.falling_edges(HUM)[0] - on_at >= 30000


def test_fan_rh_hysteresis():
    b = mk(dht=(95.0, 22.0))  # exactly 95 is not above 95
    b.run(10000)
    assert b.pin(FANS) == 0
    b.env.dht = (96.0, 22.0)
    b.run(10000)
    assert b.pin(FANS) == 1 and b.fw.fan_reason == "RH"
    b.env.dht = (92.0, 22.0)  # above 90: keeps running
    b.run(40000)
    assert b.pin(FANS) == 1
    b.env.dht = (89.0, 22.0)
    b.run(40000)
    assert b.pin(FANS) == 0


def test_fan_co2_hysteresis_and_reason_text():
    b = mk(co2=1000)
    b.run(190000)
    assert b.pin(FANS) == 0
    b.env.co2 = 1001
    b.run(10000)
    assert b.pin(FANS) == 1 and b.fw.fan_reason == "CO2"
    b.env.co2 = 900
    b.run(40000)
    assert b.pin(FANS) == 1
    b.env.co2 = 799
    b.run(40000)
    assert b.pin(FANS) == 0
    assert b.fw.fan_reason == "-"


def test_fan_reason_both():
    b = mk(co2=1500, dht=(97.0, 22.0))
    b.run(190000)
    assert b.fw.fan_reason == "CO2+RH"


def test_cooler_thresholds():
    b = mk(dht=(88.0, 24.0), ds_temps=[24.0, 24.0])  # exactly 24 is not above
    b.run(190000)  # also past the 3 min boot min-OFF of proposal 04, so both modes behave the same
    assert b.pin(COOLER) == 0
    b.env.dht = (88.0, 24.1)
    b.run(10000)
    assert b.pin(COOLER) == 1
    b.env.dht = (88.0, 21.5)  # above 21: stays on
    b.run(250000)
    assert b.pin(COOLER) == 1
    b.env.dht = (88.0, 21.0)  # at/below 21: off
    b.run(10000)
    assert b.pin(COOLER) == 0


def test_cooler_waits_min_on_time_before_stopping():
    b = mk(dht=(88.0, 26.0))
    b.run(190000)  # patched model waits 3 min after boot (proposal 04); original starts at once
    on_at = b.rising_edges(COOLER)[0]
    b.env.dht = (88.0, 20.0)
    b.run(200000)
    assert b.falling_edges(COOLER)[0] - on_at >= 180000


def test_summary_lines_have_the_documented_format():
    b = mk()
    b.run(6000)
    all_line = [s for s in b.lines() if s.startswith("ALL,")][0]
    ctrl = [s for s in b.lines() if s.startswith("CTRL,")][0]
    assert all_line.startswith("ALL,t1=")
    assert "airT=22.0,rh=88.0," in all_line and "co2warm=1" in all_line
    assert ctrl == "CTRL,mode=AUTO,fan=0,hum=0,cool=0,pump=0,fanWhy=-"


def test_summary_marks_err_fields():
    b = mk(dht=None, ds_temps=[None, None], soil_raw=(10, 10), co2=None)
    b.run(30000)
    s = [x for x in b.lines() if x.startswith("ALL,")][-1]
    for key in ("t1=ERR", "tavg=ERR", "airT=ERR,rh=ERR", "soil1=ERR", "soil2=ERR", "soil=ERR", "co2=ERR"):
        assert key in s
