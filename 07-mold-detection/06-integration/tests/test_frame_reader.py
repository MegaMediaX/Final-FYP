import io

import pytest

import fake_stream as fs
import frame_reader as fr

J1 = fs.make_jpeg(1)
J2 = fs.make_jpeg(2)


def parse(data, chunk=None, **kw):
    p = fr.FrameParser(**kw)
    ev = []
    if chunk is None:
        ev += p.feed(data)
    else:
        for i in range(0, len(data), chunk):
            ev += p.feed(data[i:i + chunk])
    ev += p.flush()
    return ev, p


def frames(ev):
    return [e for e in ev if isinstance(e, fr.Frame)]


def texts(ev):
    return [e for e in ev if isinstance(e, fr.TextLine)]


def test_good_frame_roundtrip():
    ev, p = parse(fs.frame_bytes("CAM1", J1))
    f = frames(ev)
    assert len(f) == 1 and f[0].ok and f[0].camera == "CAM1" and f[0].data == J1
    assert [t.text for t in texts(ev)] == ["DONE CAM1"]
    assert p.stats["frames_ok"] == 1


@pytest.mark.parametrize("chunk", [1, 2, 7, 256, 4096])
def test_chunking_does_not_change_result(chunk):
    stream = fs.build_stream(cycles=2, cameras=("CAM1", "CAM2"))
    whole, _ = parse(stream)
    split, _ = parse(stream, chunk=chunk)
    assert whole == split
    assert len(frames(whole)) == 4


def test_boot_text_and_session_lines_are_text():
    ev, _ = parse(fs.build_stream(cycles=1))
    t = [x.text for x in texts(ev)]
    assert any("CAPTURE CONTROLLER READY" in x for x in t)
    assert "CAPTURE START" in t and "CAPTURE END" in t


def test_two_cameras_interleaved_over_two_sets():
    ev, _ = parse(fs.capture_set({"CAM1": J1, "CAM2": J2}) + fs.capture_set({"CAM2": J1, "CAM1": J2}))
    assert [(f.camera, f.data) for f in frames(ev)] == [("CAM1", J1), ("CAM2", J2), ("CAM2", J1), ("CAM1", J2)]


def test_garbage_between_frames_is_skipped():
    noise = bytes(range(256)) * 3 + b"\n\x00\xff\xfe junk \r\n"
    ev, _ = parse(fs.frame_bytes("CAM1", J1) + noise + fs.frame_bytes("CAM2", J2))
    assert [f.camera for f in frames(ev) if f.ok] == ["CAM1", "CAM2"]


def test_long_garbage_without_newline_does_not_grow_buffer():
    p = fr.FrameParser()
    p.feed(b"\x01" * 50000)
    assert len(p._buf) <= fr.MAX_LINE + 64
    ev = p.feed(b"\n" + fs.frame_bytes("CAM1", J1))
    assert frames(ev)[0].ok
    assert p.stats["garbage_bytes"] > 0


def test_header_glued_to_boot_text():
    ev, _ = parse(b"ets rst:0x1IMG CAM1 %d\n" % len(J1) + J1)
    assert frames(ev)[0].ok
    assert any(t.text.startswith("ets rst") for t in texts(ev))


def test_crlf_header():
    ev, _ = parse(b"IMG CAM1 %d\r\n" % len(J1) + J1)
    assert frames(ev)[0].ok


def test_error_lines_counted():
    ev, p = parse(fs.capture_set({"CAM1": None, "CAM2": J2}))
    assert p.stats["errors"] == 1
    assert [t for t in texts(ev) if t.kind == "error"][0].text == "ERROR CAM1 no reply to CAPTURE"
    assert len(frames(ev)) == 1


def test_stalled_frame_is_truncated_and_stream_resyncs():
    stream = (b"CAPTURE START\n" + fs.stalled_frame("CAM1", J1, len(J1) // 2)
              + fs.frame_bytes("CAM2", J2) + b"CAPTURE END\n")
    ev, p = parse(stream, chunk=100)
    f = frames(ev)
    assert [(x.camera, x.status) for x in f] == [("CAM1", fr.TRUNCATED), ("CAM2", fr.OK)]
    assert f[0].data == J1[: len(J1) // 2] and f[1].data == J2
    assert p.stats["errors"] == 1


def test_stall_with_zero_bytes_sent():
    ev, _ = parse(fs.stalled_frame("CAM1", J1, 0) + fs.frame_bytes("CAM2", J2))
    assert [x.status for x in frames(ev)] == [fr.TRUNCATED, fr.OK]


def test_lost_bytes_mid_frame_detected_by_done_marker():
    cut = J1[:500] + J1[600:]            # 100 bytes lost in transit, header still says len(J1)
    stream = f"IMG CAM1 {len(J1)}\n".encode() + cut + b"DONE CAM1\n" + fs.frame_bytes("CAM2", J2)
    ev, _ = parse(stream)
    assert [x.status for x in frames(ev)] == [fr.TRUNCATED, fr.OK]


def test_eof_in_payload_is_truncated():
    ev, _ = parse(fs.frame_bytes("CAM1", J1)[: len(J1) // 2])
    assert frames(ev)[0].status == fr.TRUNCATED


def test_eof_with_partial_line_kept_as_text():
    ev, _ = parse(b"CAPTURE ST")
    assert texts(ev)[0].text == "CAPTURE ST"


def test_bad_soi_and_bad_eoi():
    bad_soi = b"\x00\x00" + J1[2:]
    bad_eoi = J1[:-2] + b"\x00\x00"
    ev, _ = parse(fs.frame_bytes("CAM1", bad_soi) + fs.frame_bytes("CAM1", bad_eoi))
    assert [x.status for x in frames(ev)] == [fr.BAD_SOI, fr.BAD_EOI]


def test_trailing_pad_after_eoi_is_trimmed():
    ev, _ = parse(fs.frame_bytes("CAM1", J1 + b"\x00\x00\x00"))
    f = frames(ev)[0]
    assert f.ok and f.data == J1


@pytest.mark.parametrize("hdr", [b"IMG CAM1 0\n", b"IMG CAM1 99999999999\n"])
def test_bad_lengths_are_not_frames(hdr):
    ev, p = parse(hdr + fs.frame_bytes("CAM1", J1))
    assert [f.ok for f in frames(ev)] == [True]
    assert p.stats["bad_headers"] == 1


def test_non_numeric_length_is_plain_text():
    ev, _ = parse(b"IMG CAM1 abc\n")
    assert not frames(ev) and texts(ev)[0].text == "IMG CAM1 abc"


def test_max_len_configurable():
    ev, p = parse(fs.frame_bytes("CAM1", J1), max_len=100)
    assert not frames(ev) and p.stats["bad_headers"] == 1


def test_protocol_conflict_capture_ok_header_accepted():
    ev, _ = parse(b"CAPTURE_OK,%d\n" % len(J1) + J1, default_camera="CAM2")
    f = frames(ev)[0]
    assert f.ok and f.camera == "CAM2" and f.data == J1


def test_protocol_conflict_ping_snap_lines_are_alt_protocol_text():
    ev, p = parse(b"PONG CAM1\nPING\nSNAP\nCAM2 READY\nPHOTO_SAVED /a.jpg\nCAPTURE_FAIL\n" + fs.frame_bytes("CAM1", J1))
    kinds = [t.kind for t in texts(ev)]
    assert kinds.count("alt_protocol") == 5 and "error" in kinds
    assert len(frames(ev)) == 1 and p.stats["alt_protocol"] == 5


def test_iter_events_from_file_like():
    ev = list(fr.iter_events(io.BytesIO(fs.build_stream(2)), chunk_size=333))
    assert len(frames(ev)) == 2


def test_jpeg_marker_bytes_inside_payload_do_not_confuse():
    tricky = fs.make_jpeg(3)
    assert fr.check_jpeg(tricky)[0] == fr.OK
    ev, _ = parse(fs.frame_bytes("CAM1", tricky), chunk=1)
    assert frames(ev)[0].data == tricky
