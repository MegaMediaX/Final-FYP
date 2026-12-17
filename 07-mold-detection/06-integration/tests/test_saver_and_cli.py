import datetime as dt
import io
import json
import pathlib
import re

import pytest
from PIL import Image

import fake_stream as fs
import frame_reader as fr
import status_export

# Contract copied from molddet default config (input.filename_regex / ignore_regex)
NAME = re.compile(r"^(CAM\d)_(\d{8}_\d{6})\.jpg$")
T0 = dt.datetime(2026, 12, 20, 14, 0, 0)


def fixed_clock(t=T0):
    return lambda: t


def stepping(step=3600):
    return fr.make_clock(T0.isoformat(), step)


def test_saved_name_matches_detector_regex(tmp_path):
    s = fr.FrameSaver(tmp_path, fixed_clock())
    p = s.save(fr.Frame("CAM1", fs.make_jpeg(1), fr.OK, 1))
    m = NAME.match(p.name)
    assert m and m.group(1) == "CAM1" and m.group(2) == "20261220_140000"
    assert dt.datetime.strptime(m.group(2), "%Y%m%d_%H%M%S") == T0


def test_same_second_collision_moves_stamp_forward_and_keeps_both(tmp_path):
    s = fr.FrameSaver(tmp_path, fixed_clock())
    a = s.save(fr.Frame("CAM1", fs.make_jpeg(1), fr.OK, 1))
    b = s.save(fr.Frame("CAM1", fs.make_jpeg(2), fr.OK, 1))
    assert a != b and a.read_bytes() != b.read_bytes() and a.name < b.name


def test_latest_written_and_ignored_by_detector_pattern(tmp_path):
    s = fr.FrameSaver(tmp_path, fixed_clock())
    j = fs.make_jpeg(1)
    s.save(fr.Frame("CAM2", j, fr.OK, len(j)))
    assert (tmp_path / "latest_CAM2.jpg").read_bytes() == j
    assert re.match(r"^latest_", "latest_CAM2.jpg")


def test_no_temp_files_left_and_index_written(tmp_path):
    s = fr.FrameSaver(tmp_path, stepping(), index_size=2)
    for i in range(3):
        s.save(fr.Frame("CAM1", fs.make_jpeg(i), fr.OK, 1))
    assert not list(tmp_path.glob("*.tmp"))
    idx = (tmp_path / "frames_index.js").read_text()
    payload = json.loads(idx.removeprefix("window.FRAMES_INDEX = ").rstrip().rstrip(";"))
    assert len(payload["frames"]["CAM1"]) == 2


def test_bad_frames_not_saved_optionally_kept(tmp_path):
    s = fr.FrameSaver(tmp_path / "photos", fixed_clock(), reject_dir=tmp_path / "rej")
    assert s.save(fr.Frame("CAM1", b"abc", fr.TRUNCATED, 10)) is None
    assert s.save(fr.Frame("CAM1", b"", fr.TRUNCATED, 10)) is None
    assert s.rejected == 2
    assert not list((tmp_path / "photos").glob("CAM*"))
    assert len(list((tmp_path / "rej").iterdir())) == 1


def test_bad_frames_dropped_without_reject_dir(tmp_path):
    s = fr.FrameSaver(tmp_path, fixed_clock())
    assert s.save(fr.Frame("CAM1", b"abc", fr.BAD_SOI, 3)) is None
    assert not list(tmp_path.glob("CAM*"))


def test_ingest_counts_and_logs(tmp_path):
    data = fs.capture_set({"CAM1": fs.make_jpeg(1), "CAM2": None}) + fs.stalled_frame("CAM1", fs.make_jpeg(2), 50)
    log = []
    s = fr.FrameSaver(tmp_path, stepping())
    n = fr.ingest(fr.iter_events(io.BytesIO(data)), s, log.append)
    assert n == 1 and s.rejected == 1
    assert any("[error]" in m for m in log) and any("[reject]" in m for m in log)


def test_replay_clock_steps():
    c = fr.make_clock("2026-01-01T00:00:00", 60)
    assert c() == dt.datetime(2026, 1, 1, 0, 0, 0) and c() == dt.datetime(2026, 1, 1, 0, 1, 0)
    assert isinstance(fr.make_clock(None, 1)(), dt.datetime)


@pytest.mark.parametrize("dev", ["/dev/ttyUSB0", "/dev/cu.usbserial-1", "COM5", "/dev/serial/by-id/x"])
def test_serial_devices_refused(dev):
    with pytest.raises(ValueError):
        fr.open_source(dev)


def test_open_source_stdin_and_file(tmp_path, monkeypatch):
    f = tmp_path / "s.bin"
    f.write_bytes(b"x")
    with fr.open_source(str(f)) as fh:
        assert fh.read() == b"x"
    class Fake:  # stand-in for sys.stdin
        buffer = io.BytesIO(b"y")
    monkeypatch.setattr("sys.stdin", Fake)
    assert fr.open_source("-").read() == b"y"


def test_cli_end_to_end_file(tmp_path, capsys):
    stream = tmp_path / "s.bin"
    stream.write_bytes(fs.build_stream(cycles=2, cameras=("CAM1", "CAM2")) + fs.stalled_frame("CAM1", fs.make_jpeg(9), 10))
    rc = fr.main(["--input", str(stream), "--photos", str(tmp_path / "photos"), "--start", "2026-12-20T14:00:00",
                  "--step", "3600", "--quiet"])
    out = capsys.readouterr().out
    assert rc == 0 and "saved 4 frame(s), rejected 1" in out
    assert len(list((tmp_path / "photos").glob("CAM1_*.jpg"))) == 2


def test_cli_warns_on_alt_protocol(tmp_path, capsys):
    stream = tmp_path / "s.bin"
    stream.write_bytes(b"PONG CAM1\n")
    fr.main(["--input", str(stream), "--photos", str(tmp_path / "p"), "--quiet"])
    assert "mismatched firmware" in capsys.readouterr().out


def test_cli_refuses_serial_and_missing(tmp_path, capsys):
    assert fr.main(["--input", "/dev/ttyUSB0", "--photos", str(tmp_path)]) == 2
    assert fr.main(["--input", str(tmp_path / "nope"), "--photos", str(tmp_path)]) == 2
    assert "error" in capsys.readouterr().err


def test_fake_stream_cli_uses_sample_images(tmp_path, capsys):
    imgs = tmp_path / "imgs"
    imgs.mkdir()
    Image.new("RGB", (100, 80), (10, 120, 30)).save(imgs / "a.png")
    out = tmp_path / "s.bin"
    assert fs.main(["--out", str(out), "--images", str(imgs), "--cycles", "2", "--cameras", "CAM1,CAM2"]) == 0
    ev = list(fr.iter_events(io.BytesIO(out.read_bytes())))
    ok = [e for e in ev if isinstance(e, fr.Frame) and e.ok]
    assert len(ok) == 4
    assert Image.open(io.BytesIO(ok[0].data)).size == (640, 480)


def test_status_export(tmp_path):
    src = tmp_path / "status.json"
    src.write_text(json.dumps({"system_status": "OK", "cameras": []}))
    dest = tmp_path / "status.js"
    assert status_export.export_status_js(src, dest)
    assert dest.read_text().startswith("window.MOLD_STATUS = {")
    assert not status_export.export_status_js(tmp_path / "missing.json", dest)
    src.write_text("{broken")
    assert not status_export.export_status_js(src, dest)
    assert status_export.main(["--status", str(src), "--dest", str(dest)]) == 1
    src.write_text("{}")
    assert status_export.main(["--status", str(src), "--dest", str(dest)]) == 0


def test_viewer_references_expected_paths_and_no_network():
    html = (pathlib.Path(__file__).resolve().parents[1] / "viewer" / "index.html").read_text()
    for needle in ["/latest_", "/annotated/", "_latest_annot.jpg", "status.js", "frames_index.js", "setInterval"]:
        assert needle in html
    assert not re.search(r"https?://", html)
    assert not re.search(r"\bfetch\s*\(|XMLHttpRequest", html)   # must work from file://


def test_end_to_end_stream_to_detector(tmp_path):
    """fake stream -> reader -> photos/ -> molddet.run -> annotated output exists (molddet unmodified)."""
    from molddet.run import main as molddet_main
    stream = tmp_path / "s.bin"
    stream.write_bytes(fs.build_stream(cycles=4, cameras=("CAM1",)))
    photos, out = tmp_path / "photos", tmp_path / "mold_out"
    assert fr.main(["--input", str(stream), "--photos", str(photos), "--start", "2026-12-20T08:00:00",
                    "--step", "3600", "--quiet"]) == 0
    assert len(list(photos.glob("CAM1_*.jpg"))) == 4
    assert molddet_main(["--frames", str(photos), "--out", str(out)]) == 0
    assert (out / "annotated" / "CAM1_latest_annot.jpg").is_file()
    status = out / "status.json"
    assert status.is_file()
    assert status_export.export_status_js(status, out / "status.js")
