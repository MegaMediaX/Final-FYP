import io
import json
import sys
from pathlib import Path

import pytest
from fyplog import cli
import synth

FIX = Path(__file__).parent / "fixtures"


def write_log(path, lines):
    path.write_text("\n".join(lines) + "\n")
    return path


def good_lines(n=800):
    out = synth.boot()
    for _ in range(n):
        out += synth.pair(airT=22.0, rh=87.0, co2=700)
    return out


def test_replay_writes_csv_events_checks_and_plots(tmp_path, capsys):
    log = write_log(tmp_path / "s.log", good_lines(50) + ["MODE,MANUAL,cmd=F1"])
    out = tmp_path / "out"
    rc = cli.main(["--replay", str(log), "--out", str(out), "--no-plots"])
    assert rc == 0
    assert (out / "log.csv").read_text().startswith("row,boot,t_s,")
    assert (out / "events.csv").exists()
    data = json.loads((out / "checks.json").read_text())
    assert {"summary", "results", "parse"} <= set(data)
    assert (out / "checks.txt").read_text().startswith("step")
    assert "parsed" in capsys.readouterr().out


def test_replay_with_plots_uses_matplotlib_when_present(tmp_path):
    pytest.importorskip("matplotlib")
    log = write_log(tmp_path / "s.log", good_lines(40))
    out = tmp_path / "o"
    assert cli.main(["--replay", str(log), "--out", str(out)]) == 0
    assert (out / "overview.png").exists() and (out / "relays.png").exists()


def test_stdin_stream(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("\n".join(good_lines(5)) + "\n"))
    assert cli.main(["--out", str(tmp_path / "o"), "--no-plots"]) == 0
    assert (tmp_path / "o" / "log.csv").exists()


def test_dash_means_stdin(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("\n".join(good_lines(5)) + "\n"))
    assert cli.main(["--replay", "-", "--out", str(tmp_path / "o"), "--no-plots"]) == 0


def test_strict_exit_code_on_fail(tmp_path):
    lines = []
    for _ in range(5):
        lines += synth.pair(airT=22.0, cool=0)
    lines += synth.pair(airT=22.0, cool=1) * 2
    log = write_log(tmp_path / "bad.log", lines)
    assert cli.main(["--replay", str(log), "--out", str(tmp_path / "o"), "--no-plots"]) == 0
    assert cli.main(["--replay", str(log), "--out", str(tmp_path / "o2"), "--no-plots", "--strict"]) == 1


def test_missing_file_gives_error_code_2(tmp_path, capsys):
    assert cli.main(["--replay", str(tmp_path / "nope.log"), "--out", str(tmp_path / "o")]) == 2
    assert "cannot read" in capsys.readouterr().err


def test_empty_input_is_reported(tmp_path, capsys):
    log = write_log(tmp_path / "e.log", ["boot noise only", ""])
    assert cli.main(["--replay", str(log), "--out", str(tmp_path / "o"), "--no-plots"]) == 3
    assert "no ALL/CTRL" in capsys.readouterr().err


def test_target_overrides(tmp_path):
    log = write_log(tmp_path / "s.log", good_lines(20))
    out = tmp_path / "o"
    cli.main(["--replay", str(log), "--out", str(out), "--no-plots", "--t-max", "21.0"])
    res = {r["name"]: r["status"] for r in json.loads((out / "checks.json").read_text())["results"]}
    assert res["auto.temp_18_25"] == "FAIL"


def test_no_serial_port_api_is_imported():
    import fyplog
    import pkgutil
    for m in pkgutil.iter_modules(fyplog.__path__):
        src = (Path(fyplog.__file__).parent / f"{m.name}.py").read_text()
        assert "import serial" not in src and "from serial" not in src


@pytest.mark.parametrize("name", ["good_auto_2h.log", "pump_reset_risk.log", "cooler_reboot_risk.log",
                                  "manual_commands.log", "sensor_err_noise.log"])
def test_fixture_files_replay(name, tmp_path):
    assert (FIX / name).exists()
    assert cli.main(["--replay", str(FIX / name), "--out", str(tmp_path / "o"), "--no-plots"]) == 0
    data = json.loads((tmp_path / "o" / "checks.json").read_text())
    res = {r["name"]: r["status"] for r in data["results"]}
    expect = EXPECT[name]
    for k, v in expect.items():
        assert res[k] == v, (name, k, res[k])


EXPECT = {
    "good_auto_2h.log": {"auto.temp_18_25": "PASS", "auto.rh_85_90": "PASS",
                         "auto.co2_below_1000": "PASS", "auto.run_length": "PASS",
                         "cooler.thresholds": "PASS", "cooler.min_times_3min": "PASS",
                         "relay.fan_hysteresis": "PASS", "relay.humidifier_85_90": "PASS",
                         "pump.lockout_10min": "PASS", "pump.only_when_dry": "PASS"},
    "pump_reset_risk.log": {"pump.lockout_10min": "FAIL", "pump.boot_pulse": "WARN"},
    "cooler_reboot_risk.log": {"cooler.min_times_3min": "FAIL"},
    "manual_commands.log": {"fans.manual_commands": "PASS", "humidifier.manual_commands": "PASS",
                            "pump.manual_pulse": "PASS", "auto.no_unknown_commands": "WARN"},
    "sensor_err_noise.log": {"relay.failsafe_err": "PASS"},
}


def test_python_dash_m_entry_point(tmp_path):
    import os
    import subprocess
    src = Path(__file__).parent.parent / "src"
    env = dict(os.environ, PYTHONPATH=str(src))
    log = write_log(tmp_path / "s.log", good_lines(5))
    r = subprocess.run([sys.executable, "-m", "fyplog", "--replay", str(log), "--out",
                        str(tmp_path / "o"), "--no-plots"], env=env, capture_output=True, text=True)
    assert r.returncode == 0 and "parsed 5 rows" in r.stdout
