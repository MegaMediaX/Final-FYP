# 06-integration: camera stream to mold detector (WP4)
Part of 07-mold-detection. Host-side only. No serial port or board is ever opened; Ameer's scripts are read, never run or edited; molddet is imported unchanged.

| File | Purpose |
|---|---|
| `frame_reader.py` | `FrameParser` (bytes to `Frame`/`TextLine` events), `FrameSaver` (atomic JPEG writes), CLI |
| `fake_stream.py` | Fake controller byte streams (good, no-reply, stalled frames); CLI builds a stream from sample images |
| `status_export.py` | Copies `mold_out/status.json` to `status.js` so the viewer works from `file://` |
| `viewer/index.html` | Static page: live, annotated, status, last-N thumbnails; auto-refresh, no server, no network |
| `tests/` | 48 pytest tests incl. end-to-end stream to `molddet.run` |

## Run
Verified 2026-12-18 on a fake stream (scratch folders, paths below as written). Review fix L4: the earlier text used the v1 detector `molddet.run` with paths that pointed inside `03-code`. Current detector is `molddet2`; v1 is only used by the end-to-end test.
```
cd 07-mold-detection/06-integration
PY=../03-code/.venv/bin/python
$PY -m pytest -q --cov=frame_reader --cov=fake_stream --cov=status_export    # 48 pass, 99 %
$PY fake_stream.py --out /tmp/s.bin --cycles 4 --cameras CAM1,CAM2
$PY frame_reader.py --input /tmp/s.bin --photos photos --start 2026-12-20T08:00:00 --step 3600
# detector: run from ../03-code WITHOUT python -I (the package is found through the current folder); paths point back here
(cd ../03-code && .venv/bin/python -m molddet2.run --frames ../06-integration/photos --out ../06-integration/mold_out --config configs/tuned-cam1.yaml)
$PY status_export.py --status mold_out/status.json --dest mold_out/status.js
# open viewer/index.html?photos=../photos&out=../mold_out&cams=CAM1,CAM2  (paths relative to the viewer)
```
`molddet2` without `--config` runs with no reference card (WATCH only) and processes only CAM1 unless the config lists more cameras. `configs/tuned-cam1.yaml` is the frozen synthetic-tuned config (card rectangles of the synthetic camera, not a real one).
Live capture: let another tool write the board's bytes to a file or pipe (`--input -`); the reader refuses `/dev/tty*` and `COMn`.

## Wire protocol (from camerascode_controller.ino, save_photos.py, live_view.py)
Laptop sends `c` at 115200. Controller prints `CAPTURE START`, then per camera `IMG CAMn <len>\n` + exactly `<len>` raw JPEG bytes + `DONE CAMn\n` (no newline between bytes and DONE), or `ERROR CAMn no reply to CAPTURE` / `camera capture failed` / `bad length in header` / `stalled with N bytes left`, then `CAPTURE END`. No checksum.

Output naming: `photos/CAMn_YYYYMMDD_HHMMSS.jpg` (laptop clock, design.md 4.1; matches `input.filename_regex`), plus `latest_CAMn.jpg` (ignored by the detector, same as live_view.py) and `frames_index.js` for the viewer. Only SOI+EOI-valid frames reach `photos/`; bad ones are dropped or kept via `--keep-rejects`. A same-second clash moves the stamp forward one second.

## Protocol conflict and tolerance
Three command sets exist in the sources (STATUS issue 1, Claude_REVIEW.md, 03-code-analysis): `CAPTURE`/`CAPTURE_OK,<len>`/`CAPTURE_FAIL` (camerascode pair), `PING`/`PONG` (wiring tests), `SNAP`/`PHOTO_SAVED` (earlier local sketch). Only the first carries image bytes. The parser accepts `IMG` frames (controller path); accepts a bare `CAPTURE_OK,<len>` header as a frame of `--camera` (camera wired straight to the host); classifies PING/PONG/SNAP/PHOTO_SAVED/READY lines as `alt_protocol` text, counts them and warns in the CLI summary. It also detects a stalled frame (the controller returns early and the ERROR text follows the short payload; save_photos.py would swallow that text into the JPEG and desync) and resyncs on the `ERROR`/`IMG`/`DONE`/`CAPTURE` markers.

## Assumptions to confirm with Ameer
1. Controller firmware is `camerascode_controller.ino` as read (never run on hardware); `DONE CAMn` follows the bytes directly.
2. Timestamps are the laptop clock at receipt, not capture time (no DS3231).
3. Frames are 640x480 JPEG (detector `input.expected_size`); camera ids are `CAM1`/`CAM2` (single digit).
4. A bare `CAPTURE_OK,<len>` stream is only for direct camera-to-host tests; the camera is given by `--camera`.
5. Max frame 2 MB; up to 8 pad bytes after FFD9 tolerated.

Note: `molddet.run` has no `--once`; it replays a frames folder (`--frames/--out`), which the end-to-end test uses.
