"""Original WP1 tests, run against the patched copy with every patch OFF: must still all pass.
Proves that the copy with flags off is the same model as 08-control-sim."""
import pytest

from control_sim import firmware


@pytest.fixture(autouse=True)
def _all_patches_off(monkeypatch):
    monkeypatch.setattr(firmware, "DEFAULT_PATCHES", firmware.Patches.none())
