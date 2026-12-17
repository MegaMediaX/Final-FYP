"""Normal-operation tests (thresholds, sensors) run twice: patches OFF and patches ON. Same asserts both times."""
import pytest

from control_sim import firmware


@pytest.fixture(autouse=True, params=["patches_off", "patches_on"])
def _both_modes(request, monkeypatch):
    p = firmware.Patches.none() if request.param == "patches_off" else firmware.Patches.all()
    monkeypatch.setattr(firmware, "DEFAULT_PATCHES", p)
