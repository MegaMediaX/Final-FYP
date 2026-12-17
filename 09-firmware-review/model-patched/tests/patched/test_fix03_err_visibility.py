"""Proposal 03 (R3): actuation on a single sensor loss stays as is (that is the good design),
but the operator now gets one WARN line per change, and the header claim is corrected."""
FANS, COOLER, HUM = 19, 25, 18


def warns(b):
    return [s for s in b.lines() if s.startswith(("WARN,", "INFO,"))]


def test_co2_lost_alone_fans_still_follow_rh_and_warning_is_printed(mode, mk_off, mk_on):
    b = (mk_off if mode == "off" else mk_on)(co2=None, dht=(97.0, 22.0))
    b.run(200000)
    assert b.pin(FANS) == 1  # unchanged actuation in both modes
    if mode == "off":
        assert warns(b) == []  # silent today (only co2=ERR in the 5 s summary)
    else:
        assert "WARN,unused_inputs=CO2 " in warns(b)


def test_dht_lost_cooler_keeps_running_on_ds18b20_and_warns(mode, mk_off, mk_on):
    b = (mk_off if mode == "off" else mk_on)(dht=None, ds_temps=[26.0, 26.0])
    b.run(250000)
    assert b.pin(COOLER) == 1  # S5 unchanged
    assert b.fw.control_temp_c == 26.0
    if mode == "on":
        assert any(w.startswith("WARN,unused_inputs=") and "RH" in w for w in warns(b))


def test_one_warning_per_change_not_one_per_second(mk_on):
    b = mk_on(co2=None)
    b.run(60000)  # sensors start one after the other: a few lines in the first seconds are expected
    settled = list(warns(b))
    assert settled[-1] == "WARN,unused_inputs=CO2 "
    b.run(240000)  # the CO2 warm-up ends and the sensor stays lost: same state, no new line
    assert warns(b) == settled


def test_info_line_when_everything_is_back(mk_on):
    b = mk_on(co2=600)
    b.run(200000)
    assert warns(b)[-1] == "INFO,all_inputs_used"
    b.env.co2 = None
    b.run(40000)
    assert warns(b)[-1].startswith("WARN,unused_inputs=CO2")
    b.env.co2 = 600
    b.run(40000)
    assert warns(b)[-1] == "INFO,all_inputs_used"


def test_both_sources_lost_still_cut_the_devices_in_auto(mk_on):
    b = mk_on(dht=(97.0, 26.0), ds_temps=[26.0, 26.0], co2=None)
    b.run(200000)
    assert b.pin(COOLER) == 1
    b.env.all_air_sensors_err()
    b.run(60000)
    assert b.pin(COOLER) == 0 and b.pin(FANS) == 0 and b.pin(HUM) == 0


def test_soil_loss_is_reported_and_pump_never_starts(mk_on):
    b = mk_on(soil_raw=(10, 10))
    b.run(30000)
    assert any("SOIL" in w for w in warns(b))
    assert b.rising_edges(23) == []
