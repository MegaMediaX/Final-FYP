"""Tests for the proposals. Fixtures give explicit boards: `off` (original behaviour) and `on` (all patches)."""
import pytest

from control_sim import Board, Environment, Patches


def make(patches, **kw):
    base = dict(dht=(88.0, 22.0), ds_temps=[22.0, 22.0], soil_raw=(2000, 2000), co2=600)
    dt = kw.pop("dt_ms", 100)
    base.update(kw)
    return Board(Environment(**base), dt_ms=dt, patches=patches)


@pytest.fixture(params=["off", "on"])
def mode(request):
    return request.param


@pytest.fixture
def mk_off():
    return lambda **kw: make(Patches.none(), **kw)


@pytest.fixture
def mk_on():
    return lambda **kw: make(Patches.all(), **kw)
