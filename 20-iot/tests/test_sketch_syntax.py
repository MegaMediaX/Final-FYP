"""Host syntax/type check of the sketch with stub headers. NOT an ESP32 compile."""
import shutil
import subprocess

import pytest

from conftest import ROOT

SKETCH = ROOT / "sketch" / "fyp_iot_client"


@pytest.mark.parametrize("remote", [0, 1])
def test_sketch_passes_host_syntax_check(tmp_path, remote):
    for name in ("fyp_core.h", "secrets.h.example"):
        shutil.copy(SKETCH / name, tmp_path / name.replace(".example", ""))
    text = (tmp_path / "secrets.h").read_text().replace("REMOTE_COMMANDS 0", f"REMOTE_COMMANDS {remote}")
    (tmp_path / "secrets.h").write_text(text)
    # The Arduino builder adds Arduino.h and function prototypes; the sketch defines before use.
    (tmp_path / "sketch.cpp").write_text('#include <Arduino.h>\n' + (SKETCH / "fyp_iot_client.ino").read_text())
    result = subprocess.run(["g++", "-std=gnu++11", "-fsyntax-only", "-Wall", "-Wextra", "-Werror",
                             "-I", str(ROOT / "tests" / "stubs"), "-I", str(tmp_path), str(tmp_path / "sketch.cpp")],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr[-3000:]
