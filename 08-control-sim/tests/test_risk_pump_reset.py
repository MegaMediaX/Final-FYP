"""RISK 2: pump pulses at the first soil read after every reset (.ino lines 366, 402, 435-437).

pumpEverRun is a RAM variable, so the 10-min lockout (PUMP_LOCKOUT_MS) is forgotten on reset.
"""
from control_sim import Board, Environment
from control_sim.env import SOIL_IN_AIR

PUMP = 23


def dry_board(dt=100):
    return Board(Environment(dht=(88.0, 22.0), ds_temps=[22.0, 22.0], soil_raw=SOIL_IN_AIR), dt_ms=dt)


def test_pump_pulses_at_first_soil_read_after_boot():
    b = dry_board(dt=10)
    b.run(3000)
    rises = b.rising_edges(PUMP)
    assert len(rises) == 1
    assert rises[0] < 2000  # first control tick after the first soil reading (~0.65 s after sensors start)
    assert b.fw.soil.moisture_pct == 0


def test_pump_pulse_lasts_five_seconds():
    b = dry_board(dt=10)
    b.run(10000)
    assert b.falling_edges(PUMP)[-1] - b.rising_edges(PUMP)[0] == 5000


def test_pump_pulses_again_after_every_reset_ignoring_the_lockout():
    """S3: three resets 30 s apart -> four pulses inside 100 s (lockout should allow one)."""
    b = dry_board()
    b.run(30000)
    for _ in range(3):
        b.reset(down_ms=200)
        b.run(30000)
    assert len(b.rising_edges(PUMP)) == 4
    gaps = [b - a for a, b in zip(b.rising_edges(PUMP), b.rising_edges(PUMP)[1:])]
    assert all(g < 600000 for g in gaps)  # each gap is far below the 10-min lockout


def test_without_reset_lockout_gives_one_pulse_every_ten_minutes():
    b = dry_board()
    b.run(1500000)  # 25 min
    rises = b.rising_edges(PUMP)
    assert len(rises) == 3
    assert all(abs((y - x) - 600000) <= 1100 for x, y in zip(rises, rises[1:]))


def test_wet_soil_gives_no_pulse_after_reset():
    b = Board(Environment(soil_raw=(2000, 2000)), dt_ms=100)
    b.run(10000)
    b.reset()
    b.run(10000)
    assert b.rising_edges(PUMP) == []


def test_soil_exactly_at_threshold_does_not_pulse():
    # raw giving 60 % on probe 1 and 60 % on probe 2 -> not below 60
    raw1 = 4095 - round(0.60 * (4095 - 1331))
    raw2 = 4095 - round(0.60 * (4095 - 1734))
    b = Board(Environment(soil_raw=(raw1, raw2)), dt_ms=100)
    b.run(5000)
    assert b.fw.soil.moisture_pct >= 60
    assert b.rising_edges(PUMP) == []


def test_pump_lockout_boundary_is_ten_minutes_from_pulse_start():
    b = dry_board()
    b.run(300000)
    assert len(b.rising_edges(PUMP)) == 1
    b.run(299000)  # now ~599 s after the pulse started
    assert len(b.rising_edges(PUMP)) == 1
    b.run(3000)
    assert len(b.rising_edges(PUMP)) == 2


def test_reset_while_pump_is_on_cuts_the_pulse_and_restarts_it():
    b = dry_board(dt=10)
    b.run(2500)
    assert b.pin(PUMP) == 1
    b.reset(down_ms=100)
    assert b.pin(PUMP) == 0
    b.run(2500)
    assert b.pin(PUMP) == 1
    assert len(b.rising_edges(PUMP)) == 2
