"""Command line: serve (mocked serve_forever), dump, poll (loopback only)."""
import json
import threading

import pytest

from conftest import ALL_OK, BANNER, CTRL_OK, make_row
from wifimock import cli
from wifimock.server import make_server
from wifimock.status import build_status


@pytest.fixture
def capfile(tmp_path):
    path = tmp_path / "cap.log"
    path.write_text("\n".join([BANNER, ALL_OK, CTRL_OK]) + "\n")
    return path


def test_dump_synthetic(capsys, validator):
    assert cli.main(["dump", "--synthetic", "--seed", "2"]) == 0
    validator.validate(json.loads(capsys.readouterr().out))


def test_dump_replay(capsys, capfile, validator):
    assert cli.main(["dump", "--replay", str(capfile)]) == 0
    data = json.loads(capsys.readouterr().out)
    validator.validate(data)
    assert data["sensors"]["co2"] == 970


def test_missing_replay_file_returns_error(capsys, tmp_path):
    assert cli.main(["dump", "--replay", str(tmp_path / "missing.log")]) == 2
    assert "error" in capsys.readouterr().err


def test_serve_builds_loopback_server(monkeypatch, capsys):
    seen = {}

    def fake_forever(self):
        seen["addr"] = self.server_address

    monkeypatch.setattr("wifimock.server.ThreadingHTTPServer.serve_forever", fake_forever)
    assert cli.main(["serve", "--synthetic", "--port", "0"]) == 0
    assert seen["addr"][0] == "127.0.0.1"
    assert "http://127.0.0.1:" in capsys.readouterr().out


def test_serve_refuses_public_host(capsys):
    assert cli.main(["serve", "--synthetic", "--host", "0.0.0.0"]) == 2
    assert "loopback" in capsys.readouterr().err


def test_serve_ctrl_c_is_clean(monkeypatch):
    def boom(self):
        raise KeyboardInterrupt

    monkeypatch.setattr("wifimock.server.ThreadingHTTPServer.serve_forever", boom)
    assert cli.main(["serve", "--synthetic", "--port", "0"]) == 0


@pytest.mark.parametrize("url", ["http://192.168.4.1/status", "https://127.0.0.1/status",
                                 "http://example.com/status", "file:///etc/passwd"])
def test_poll_refuses_non_loopback(url, capsys):
    assert cli.main(["poll", "--url", url, "--count", "1"]) == 2


def test_poll_prints_serial_lines(capsys):
    class Feed:
        def status(self):
            return build_status(make_row(), seq=1, age_s=0.0, uptime_s=5)

    srv = make_server(Feed(), port=0)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        url = f"http://127.0.0.1:{srv.server_address[1]}/status"
        assert cli.main(["poll", "--url", url, "--count", "2", "--interval", "0"]) == 0
    finally:
        srv.shutdown()
        srv.server_close()
    out = capsys.readouterr().out.splitlines()
    assert out == [ALL_OK, CTRL_OK]  # same seq twice -> printed once


def test_poll_connection_refused_returns_error(capsys):
    srv = make_server(None, port=0)
    port = srv.server_address[1]
    srv.server_close()
    assert cli.main(["poll", "--url", f"http://127.0.0.1:{port}/status", "--count", "1"]) == 1
    assert "error" in capsys.readouterr().err
