import http.server
import json
import pathlib
import sys
import threading
import urllib.error
import urllib.request

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
import pytest
import torch
from PIL import Image

import demo_lib as D
import sources as S
import build_bank
import live_demo as L


def photo(path, value=100, size=(80, 60)):
    Image.new("RGB", size, (value, value, value)).save(path)
    return path


class FakeExtractor:
    """Deterministic (1024, 8) features from the image; no weights, no GPU."""
    def __call__(self, path):
        with Image.open(path) as im:
            a = torch.from_numpy(np.asarray(im.convert("L").resize((32, 32)), np.float32).copy()) / 255
        g = torch.Generator().manual_seed(0)
        return a.reshape(1024, 1) * torch.ones(1, 8) + 0.001 * torch.rand(1024, 8, generator=g)


def test_persistence_needs_consecutive_frames_to_raise_and_clear():
    p = D.Persistence(3, 2)
    assert [p.update(x) for x in (1, 1, 0, 1, 1)] == [False] * 5
    assert p.update(1) is True
    assert p.update(0) is True
    assert p.update(0) is False


def test_holdout_is_the_last_block_in_capture_order():
    fit, held = D.split_holdout(list(range(10)))
    assert fit == list(range(7)) and held == [7, 8, 9]
    with pytest.raises(ValueError):
        D.split_holdout([1])


def test_threshold_uses_07_rule_and_margin():
    assert D.threshold_from_scores([1, 3, 2]) == 3                        # n < 20: the maximum
    assert D.threshold_from_scores(list(range(40)), margin=2.0) == 2 * 37  # (floor(0.05*40)+1)-th largest


def test_heatmap_max_equals_frozen_image_score():
    g = torch.Generator().manual_seed(1)
    bank, f = torch.rand(50, 8, generator=g), torch.rand(1024, 8, generator=g)
    d = D.patch_distances(bank, f, "cpu")
    assert d.shape == (32, 32)
    assert d.max() == pytest.approx(D.B.score_features(bank, f, "cpu"), rel=1e-6)


def test_overlay_colours_only_the_unusual_area(tmp_path):
    p = photo(tmp_path / "a.png")
    dist = np.full((32, 32), 0.1, np.float32)
    dist[:8, :8] = 2.0
    out = np.asarray(D.overlay(p, dist, threshold=1.0))
    assert tuple(out[-1, -1]) == (100, 100, 100)
    assert out[2, 2][0] > out[2, 2][2] + 50


def test_folder_source_waits_for_a_stable_file_and_takes_it_once(tmp_path):
    watch, out = tmp_path / "in", tmp_path / "out"
    watch.mkdir()
    photo(watch / "old.jpg")
    src = S.FolderSource(watch, out, prefix="new")
    assert src.grab() is None
    photo(watch / "other.jpg")
    photo(watch / "new.jpg")
    assert src.grab() is None                      # first sighting: size not yet confirmed
    got = src.grab()
    assert got.parent == out and got.name.endswith("_folder.jpg")
    assert src.grab() is None


@pytest.mark.parametrize("url", ["http://8.8.8.8/capture", "https://192.168.4.1/capture", "file:///etc/passwd"])
def test_url_source_refuses_anything_not_plain_http_on_a_private_address(url):
    with pytest.raises(ValueError):
        S.check_local_url(url)


def test_url_source_saves_a_snapshot_and_rejects_redirects(tmp_path):
    jpeg = photo(tmp_path / "s.jpg").read_bytes()

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/redirect":
                self.send_response(302)
                self.send_header("Location", "http://8.8.8.8/x")
                return self.end_headers()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(jpeg)

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        assert S.HttpSource(base + "/capture", tmp_path / "o").grab().exists()
        with pytest.raises(urllib.error.HTTPError):
            S.HttpSource(base + "/redirect", tmp_path / "o").grab()
    finally:
        srv.shutdown()


def test_webcam_pipeline_runs_with_a_synthetic_gstreamer_source(tmp_path):
    src = S.WebcamSource(0, tmp_path, warmup=3)
    src.element = ["videotestsrc"]                 # no real camera is opened
    with Image.open(src.grab()) as im:
        assert im.size == (320, 240)
    with pytest.raises(ValueError):
        S.WebcamSource(0, tmp_path, controls="x=1 ! filesink location=/tmp/x")


def test_build_load_and_detect_a_changed_patch(tmp_path):
    folder = tmp_path / "healthy"
    folder.mkdir()
    for i in range(10):
        photo(folder / f"{i:02d}.png", 100)
    meta = build_bank.build(folder, tmp_path / "bank.pt", FakeExtractor(), "cpu", min_photos=10)
    assert len(meta["fit"]) == 7 and len(meta["held"]) == 3
    det = build_bank.load(tmp_path / "bank.pt", FakeExtractor(), "cpu")
    healthy = det.score(photo(tmp_path / "h.png", 100))
    changed = Image.new("RGB", (80, 60), (100, 100, 100))
    changed.paste((255, 255, 255), (0, 0, 20, 15))
    changed.save(tmp_path / "c.png")
    assert healthy["score"] <= det.threshold < det.score(tmp_path / "c.png")["score"]
    assert det.score(photo(tmp_path / "d.png", 200))["light_warning"]
    with pytest.raises(SystemExit):
        build_bank.build(folder, tmp_path / "x.pt", FakeExtractor(), "cpu")   # fewer than 30


def test_replay_plan_never_touches_test_and_keeps_threshold_photos_out_of_the_playlist():
    for domain in ("D-ZEN", "D-MEND"):
        fit, thr, playlist = L.replay_plan(domain)
        assert {r["split"] for r in fit} == {"TRAIN"}
        assert {r["split"] for r in thr + playlist} == {"VAL"}
        assert not {r["cluster_key"] for r in thr} & {r["cluster_key"] for r in playlist}
        assert all((D.RAW / r["path"]).exists() for r in fit + thr + playlist)


def test_server_is_localhost_only_and_rejects_foreign_host_header():
    state = L.State(20)
    state.frame(b"\xff\xd8x", score=1.0, threshold=2.0)
    srv = L.make_server(state, 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        assert srv.server_address[0] == "127.0.0.1"
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        assert json.load(urllib.request.urlopen(base + "/state.json"))["seq"] == 1
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(urllib.request.Request(base + "/frame.jpg", headers={"Host": "evil.example"}))
        assert e.value.code == 403
    finally:
        srv.shutdown()
