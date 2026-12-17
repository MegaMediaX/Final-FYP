"""Proposal 09 (X2): resets less than 3 min apart must not switch CO2 control off for good."""
FANS = 19


def test_reset_loop_with_high_co2(mode, mk_off, mk_on):
    b = (mk_off if mode == "off" else mk_on)(co2=1800, dht=(88.0, 22.0))
    for _ in range(4):
        b.run(120000)  # 2 min between resets: never past the 3 min warm-up
        b.reset(down_ms=200)
    b.run(60000)
    assert b.pin(FANS) == (0 if mode == "off" else 1)


def test_low_co2_during_warmup_does_not_start_fans(mk_on):
    b = mk_on(co2=600)
    b.run(120000)
    assert b.pin(FANS) == 0


def test_warmup_reading_never_holds_the_fans_on(mk_on):
    """The preheat value may only START the fans: once it is below the ON level the fans follow RH again."""
    b = mk_on(co2=1800)
    b.run(60000)
    assert b.pin(FANS) == 1
    b.env.co2 = 900  # between 800 and 1000: would be held ON with a valid reading, not in warm-up
    b.run(60000)
    assert b.fw.co2.warming_up is True
    assert b.pin(FANS) == 0


def test_after_warmup_behaviour_is_the_original_one(mk_on, mk_off):
    for mk in (mk_on, mk_off):
        b = mk(co2=1800)
        b.run(200000)
        assert b.pin(FANS) == 1
        b.env.co2 = 900
        b.run(60000)
        assert b.pin(FANS) == 1  # hysteresis holds
        b.env.co2 = 700
        b.run(60000)
        assert b.pin(FANS) == 0
