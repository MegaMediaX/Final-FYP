"""Proposal 10 (X3): manual C1/C0 must respect the Peltier 3 min protection; C1F/C0F force (bench)."""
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
        assert b.pin(COOLER) == 1  # the refused C0 left the cooler on


def test_c1_waits_for_min_off_then_works(mk_on):
    b = mk_on(dht=(88.0, 22.0))
    feed(b, "M\nC1\n")
    b.run(500)
    assert b.pin(COOLER) == 0  # still inside the 3 min after boot
    b.run(185000)
    feed(b, "C1\n")
    b.run(300)
    assert b.pin(COOLER) == 1


def test_c0_respects_min_on_and_works_after_three_minutes(mk_on):
    b = mk_on(dht=(88.0, 22.0))
    b.run(3000)  # first sensor readings in (see side effect of proposal 01)
    feed(b, "M\nC1F\n")
    b.run(2000)
    feed(b, "C0\n")
    b.run(300)
    assert b.pin(COOLER) == 1
    b.run(181000)
    feed(b, "C0\n")
    b.run(300)
    assert b.pin(COOLER) == 0


def test_forced_commands_still_bypass(mk_on):
    b = mk_on(dht=(88.0, 22.0))
    b.run(3000)
    feed(b, "M\nC1F\n")
    b.run(2300)
    feed(b, "C0F\n")
    b.run(300)
    assert b.pin(COOLER) == 0
    assert "MODE,MANUAL,cmd=C0F" in b.lines()


def test_other_manual_commands_unchanged(mk_on):
    b = mk_on(dht=(88.0, 22.0))
    feed(b, "M\nF1\nH1\n")
    b.run(300)
    assert b.pin(19) == 1 and b.pin(18) == 1
