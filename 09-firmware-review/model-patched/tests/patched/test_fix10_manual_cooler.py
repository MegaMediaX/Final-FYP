"""Proposal 10 (X3): manual C1 respects the Peltier min-OFF; C0 is never refused; C1F forces ON (bench)."""
from helpers import feed

COOLER = 25


def test_c1_c0_c1_toggling(mode, mk_off, mk_on):
    b = (mk_off if mode == "off" else mk_on)(dht=(88.0, 22.0))
    b.run(3000)
    feed(b, "M\nC1F\n" if mode == "on" else "C1\n")
    b.run(300)
    feed(b, "C0\n")
    b.run(300)
    feed(b, "C1\n")
    b.run(300)
    n = len(b.rising_edges(COOLER))
    assert n == (2 if mode == "off" else 1)  # off: relay on-off-on in under 1 s
    if mode == "on":
        assert any(s.startswith("CMD,refused=cooler min time") for s in b.lines())
        assert b.pin(COOLER) == 0  # C0 is never refused; the C1 right after it is refused (min-OFF)


def test_c1_waits_for_min_off_then_works(mk_on):
    b = mk_on(dht=(88.0, 22.0))
    feed(b, "M\nC1\n")
    b.run(500)
    assert b.pin(COOLER) == 0  # still inside the 3 min after boot
    b.run(185000)
    feed(b, "C1\n")
    b.run(300)
    assert b.pin(COOLER) == 1


def test_c0_always_switches_the_cooler_off_even_inside_min_on(mk_on):
    b = mk_on(dht=(88.0, 22.0))
    b.run(3000)  # first sensor readings in (see side effect of proposal 01)
    feed(b, "M\nC1F\n")
    b.run(2000)
    assert b.pin(COOLER) == 1
    feed(b, "C0\n")  # 2 s after the start: well inside the 3 min min-ON
    b.run(300)
    assert b.pin(COOLER) == 0
    assert not any("refused" in s for s in b.lines())
    assert "MODE,MANUAL,cmd=C0" in b.lines()


def test_c1_right_after_forced_c0_is_refused_until_min_off_passed(mk_on):
    b = mk_on(dht=(88.0, 22.0))
    b.run(3000)
    feed(b, "M\nC1F\n")
    b.run(2000)
    feed(b, "C0\n")
    b.run(300)
    feed(b, "C1\n")
    b.run(300)
    assert b.pin(COOLER) == 0
    assert any(s.startswith("CMD,refused=cooler min time") for s in b.lines())
    b.run(181000)
    feed(b, "C1\n")
    b.run(300)
    assert b.pin(COOLER) == 1


def test_c1f_still_bypasses_min_off(mk_on):
    b = mk_on(dht=(88.0, 22.0))
    b.run(3000)
    feed(b, "M\nC1F\n")
    b.run(500)
    assert b.pin(COOLER) == 1  # inside the 3 min after boot
    assert "MODE,MANUAL,cmd=C1F" in b.lines()


def test_c0f_no_longer_exists(mk_on):
    b = mk_on(dht=(88.0, 22.0))
    feed(b, "M\nC0F\n")
    b.run(300)
    assert "CMD,unknown=C0F" in b.lines()


def test_other_manual_commands_unchanged(mk_on):
    b = mk_on(dht=(88.0, 22.0))
    feed(b, "M\nF1\nH1\n")
    b.run(300)
    assert b.pin(19) == 1 and b.pin(18) == 1
