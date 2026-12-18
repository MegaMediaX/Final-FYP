# Software scope decision (besides mold detection)
Date: 2026-12-17. Decided by: lead (software). Budget: about 20 h of AI-helper work. No hardware access.
Sources: INDEX.md, 01-project-overview/overview.md, 03-status-and-progress/status-2026-12-16.md, 04-remaining-work/remaining.md, 05-research-findings/03-code-analysis.md, 07-mold-detection/INDEX.md (+ 02-design/design.md for the photo naming contract).

## Ground rules for every package
- Nothing is compiled for, uploaded to, or run on an Arduino/ESP32. No serial port is opened by any helper. Nothing is pushed or sent to anyone.
- Ameer's files in `00-inbox-raw/` stay read-only. They are not built, run or imported, not even on the host (INDEX.md hard rule). Helpers may read them only where a package says so.
- Firmware and hardware changes are Ameer's call. This plan gives him recommendations and patch text only. Nothing is applied to his files.
- Every package must pass a test on the laptop with no hardware: unit tests, recorded or synthetic data, or a review against the source with line references.
- New code: Python 3, pytest, same style as `07-mold-detection/03-code`. Any serial-port code path is written but never exercised. Tests feed it files or byte streams.

## 1. Work packages (ranked)

### WP1. Host-side behaviour model and scenario tests of the control logic (rank 1)
- **Why:** The review found five risks that cannot be shown on the bench without risking hardware: any non-`A` command (including `H0` and line noise) silently enters MANUAL and freezes fans/cooler/pump; the pump pulses at the first soil read after every reset (lockout is RAM-only); sensor ERR cuts a device only when BOTH redundant sensors fail; the cooler can start about 2 s of `millis()` after boot (corrected from "about 1 s", see 08-control-sim/docs/findings.md R4) because its min-off timer is pre-aged; MANUAL skips all ERR and min-time rules. A model that reproduces these as failing scenarios is the clearest evidence for Ameer and the report. It also feeds WP2, WP3 and the step 6/8 test plans.
- **Approach (decided):** Write a Python behaviour model of `automatic_control_code.ino` from a careful read, with a traceability table (each rule -> .ino line). Do NOT host-compile Ameer's .ino with Arduino stubs. That would mean building his file, which the hard rule forbids, and it adds stub work. The cost is that the model may drift from the code. A second, independent read of the .ino (traceability check) controls that.
- **Owner:** Sonnet writes the model and tests. Opus does the independent traceability check (reads the .ino itself, not the Sonnet summary).
- **Inputs:** `00-inbox-raw/extracted/Fyp-balamand/sensorcode/automatic_control_code/automatic_control_code.ino` (read-only, essential here), 05-research-findings/03-code-analysis.md sections 2.2-2.6 and 5.
- **Output folder:** `08-control-sim/` (`model/`, `scenarios/`, `tests/`, `traceability.md`, `findings.md`).
- **Model scope:** 1 s control tick, 5 s sensor and 60 s soil cadence, CO2 3 min warm-up, all thresholds and hystereses, min on/off timers, pump pulse/lockout, serial parser (7-char buffer, `toupper`, manual-on-any-command), boot/reset, per-sensor valid/ERR flags, relay states. Simulated clock. No real time.
- **Test approach:** pytest scenarios with fixed sensor traces. At minimum: (S1) `H0` while cooler ON -> cooler stays ON in MANUAL with DHT22 and DS18B20 both ERR; (S2) stray `x` line -> MANUAL; (S3) reset loop with soil in air -> one pump pulse per reset, plus one every 10 min; (S4) CO2 ERR alone -> fans keep following RH; (S5) DHT22 ERR alone -> cooler runs on DS18B20; (S6) reboot loop with T > 24 C -> cooler relay cycles faster than 3 min; (S7) the threshold table from 03-code-analysis 2.2 as normal-operation checks; (S8) 8-char command truncated. Each risk scenario records "current behaviour" (as coded) and "desired behaviour" (marked xfail until WP2's proposed logic is modelled). The opus check signs off `traceability.md` line by line.
- **Out of scope:** WiFi, camera board, electrical behaviour (GPIO float during reset, relay polarity, inrush), timing jitter, sensor physics, a thermal model of the box.
- **Effort:** about 6 h (model 3, scenarios 1.5, traceability check 1.5).

### WP2. Code-review and fix proposal for Ameer (patches as text, not applied) (rank 2)
- **Why:** Turns the review findings into something Ameer can accept or reject quickly. It also corrects the docs that mislead (`H0` as "go to manual", ERR claim, `ALL` line sample).
- **Owner:** Sonnet drafts. Opus reviews for safety and minimal change.
- **Inputs:** WP1 `findings.md` and scenarios, 03-code-analysis.md, remaining.md "Code risks", the .ino (read-only).
- **Output folder:** `09-firmware-review/` (`proposal.md`, `patches/*.diff` against a copy kept at `09-firmware-review/baseline/`, `doc-corrections.md`).
- **Content (recommendations only):** (P1) explicit `M` command for manual; unknown or malformed input does NOT change mode; (P2) manual-mode timeout back to AUTO (e.g. 15 min) and ERR cutoff kept in MANUAL for the cooler; (P3) pump boot hold-off (no AUTO pulse in the first N min after boot), cap on `P<n>`, and a recommended float-switch input on a spare GPIO (pin choice is Ameer's); (P4) per-device ERR rule: any loss of the sensor that drives a device turns it off, or a stated reason why not; (P5) cooler min-off enforced from boot (timer not pre-aged); (P6) optional `S` status query command; (P7) doc fixes. Each patch has: risk, change, WP1 scenario that shows it fixed (the scenario turns from xfail to pass in the model), and a hardware test step for Ameer.
- **Test approach:** Each patch's logic is mirrored in the WP1 model behind a flag. The scenario suite passes with all flags on and keeps the current-behaviour results with flags off. Patches carry an "UNCOMPILED, not bench-tested" header. The diffs must apply cleanly to the baseline copy (`git apply --check` on the copy only).
- **Out of scope:** applying patches to Ameer's files, compiling, any pin or hardware decision, rewriting the sketch structure, the wiring-test sketches (only note that they are stale).
- **Effort:** about 3.5 h.

### WP3. Sensor log parser, logger and test dashboard (rank 3)
- **Why:** Steps 2-6 and 8 have no evidence beyond serial screenshots. The 16 Dec status lists no logs, and the doc's `ALL` sample would misparse (`air=` vs `airT=`). A parser that matches the real line format, plus plots and pass/fail checks per plan step, gives Ameer and the report the missing graphs as soon as he records a session.
- **Owner:** Sonnet. A Haiku helper may generate fixture files.
- **Inputs:** Real `ALL`/`CTRL` line formats from the .ino print code (03-code-analysis 4 #3, lines 504-518, read-only), thresholds in 2.2, synthetic logs generated by WP1.
- **Output folder:** `10-data-logging/` (`fyplog/` package: `parse.py`, `logger.py`, `report.py`; `tests/`; `fixtures/`; `README.md`).
- **Features:** parse a text capture (any terminal or Arduino IDE serial log saved to a file) into tidy CSV. Tolerate partial lines, `CMD,unknown`, `MODE,*`, ERR values and boot noise. Logger: reads a file or stdin and appends timestamped CSV; a `--port` option exists for Ameer but is never run by helpers. Report: time-series plots (T, RH, CO2, soil, relay states as on/off bands, mode), per-step checks (fan hysteresis 1000/800 ppm, humidifier 85/90 %, cooler 24/21 C with 3 min min-times, pump 10 min lockout, pull-down rate for step 8), and a static HTML summary.
- **Test approach:** unit tests on line samples (valid, ERR, truncated, mixed). Round-trip on WP1-generated logs, where the checks must flag the WP1 risk scenarios (e.g. pump pulse after reset). Golden-file test of the CSV.
- **Out of scope:** live web dashboard, database, cloud, any serial port use by helpers, sensor calibration.
- **Effort:** about 4 h.

### WP4. Camera-to-mold-detector integration and live viewer (rank 4)
- **Why:** The mold detector (07) already ingests `CAMn_YYYYMMDD_HHMMSS.jpg` from `photos/` and writes `<CAM>_latest_annot.jpg`. Missing: a tested path from the controller's `IMG <cam> <len>` + JPEG stream into that folder, and one page that shows the live photo, the annotated photo and cell status. Ameer's `save_photos.py`/`live_view.py` are untested and must not be edited.
- **Owner:** Sonnet.
- **Inputs:** Frame format from `camerascode_controller.ino` and `save_photos.py` (read-only, the frame-header lines only), 07-mold-detection/02-design/design.md (naming contract, atomic latest image), `molddet/ingest.py`.
- **Output folder:** `07-mold-detection/06-integration/` (`frame_reader.py`, `fake_stream.py`, `viewer/index.html`, `tests/`).
- **Features:** a frame reader that parses the byte stream (handles boot text, `ERROR CAMn no reply`, truncated frames, JPEG SOI/EOI check, since the link has no checksum) and writes files atomically with names the detector accepts. A fake stream generator built from the sample images. A static viewer (auto-refresh, no server, no network) with live, annotated and status side by side.
- **Test approach:** pytest with fake byte streams (good frames, truncated, garbage between frames, two cameras interleaved). An end-to-end test: fake stream -> reader -> `photos/` -> molddet `--once` -> annotated output exists. Viewer: open the file locally and check that it loads the expected paths.
- **Out of scope:** camera firmware, DS3231 timestamps, scheduled capture on the board, the sensor-board-to-camera-board link, lid fog and lens-hole work, changes to Ameer's scripts.
- **Effort:** about 3 h.

### WP5. Wi-Fi reporting design spec (document plus a testable message schema) (rank 5)
- **Why:** Plan step 7 has zero code. A spec lets Ameer implement it in one pass and gives the report a design chapter. The control loop must stay offline-safe.
- **Decision (recommendation to Ameer):** The sensor board joins the farm Wi-Fi (STA) and serves a read-only HTTP status: `GET /status` returns JSON and `GET /` returns a small auto-refresh page the farmer opens on a phone. When STA fails it falls back to its own access point. MQTT is optional later (needs a broker and an always-on laptop). No actuation over Wi-Fi in this phase. Credentials come from a config file or NVS, never source. Wi-Fi tasks are non-blocking with reconnect backoff, and the control loop never waits on the network. A watchdog note is included.
- **Owner:** Opus writes the spec (design trade-offs). Sonnet writes the schema, the mock and the tests.
- **Inputs:** 03-code-analysis 2.x, 5, 6 (step 7 row), WP3 field list, overview.md (offline, report to farmer).
- **Output folder:** `11-wifi-design/` (`spec.md`, `status.schema.json`, `mock_status_server.py` (localhost only), `tests/`).
- **Test approach:** JSON Schema validates example payloads built from WP1 states. The mock server runs on 127.0.0.1 only, and the WP3 logger can poll it (`--http` source). Tests cover schema, the stale-data flag and the ERR fields. A review checklist covers the offline-safe rules.
- **Out of scope:** ESP32 Wi-Fi code (it cannot be verified without a board; Ameer writes it from the spec), remote control, cloud services, phone app, TLS/accounts, any real network exposure.
- **Effort:** about 2.5 h.

### Reserve: integration, review and write-up (about 1 h)
Opus does a final consistency pass across WP1-WP5. An INDEX.md entry is added for each new folder. Two short report-ready paragraphs per package go in `06-deliverables/software-notes.md`.

## 2. Owner, input and output summary
| WP | Owner | Main input | Output | Effort |
|---|---|---|---|---|
| WP1 Control model + scenarios | Sonnet build, Opus traceability | .ino (read-only), 03-code-analysis | `08-control-sim/` | 6 h |
| WP2 Fix proposal (patch text) | Sonnet draft, Opus review | WP1 findings, .ino | `09-firmware-review/` | 3.5 h |
| WP3 Log parser/logger/report | Sonnet (+Haiku fixtures) | .ino print format, WP1 logs | `10-data-logging/` | 4 h |
| WP4 Camera ingest + viewer | Sonnet | controller frame format, 07 design | `07-mold-detection/06-integration/` | 3 h |
| WP5 Wi-Fi spec + schema | Opus spec, Sonnet schema/mock | WP3 fields, WP1 states | `11-wifi-design/` | 2.5 h |
| Reserve | Opus | all | INDEX + 06-deliverables | 1 h |
| **Total** | | | | **20 h** |

## 3. Ranking and dependencies
1. WP1 first. It is the root of the evidence chain.
2. WP2 needs WP1 (scenarios prove each patch).
3. WP3 can start in parallel with WP1 using hand-made fixtures; its round-trip tests need WP1 logs.
4. WP4 is independent of WP1-3; it needs the 07 detector CLI (`--once`) to be usable. Run it in parallel.
5. WP5 needs the WP3 field list (schema) and WP1 states (examples). Run it last.
Parallel plan: {WP1, WP3, WP4} -> {WP2, WP5} -> reserve.
Cut order if time runs short: WP5 mock/tests (keep the spec), then the WP4 viewer (keep the reader), then the WP3 HTML summary (keep CSV + plots). WP1 and WP2 are never cut.

## 4. Skipped, and why
- **ESP32 Wi-Fi firmware, camera scheduling/DS3231 code, fixes to the stale wiring-test sketches:** firmware, not verifiable without a board or compiler, and Ameer's decision. Covered as spec (WP5) and notes (WP2) only.
- **Host-compiling Ameer's .ino with Arduino stubs:** it would build his file (hard rule), and the stub effort is not worth it in 20 h. WP1 uses a traced model instead.
- **Applying any fix to Ameer's files, or pushing to Final-FYP/Fyp-balamand:** not authorised.
- **Live web or cloud dashboard, database, phone app, MQTT broker setup:** not needed for the FYP evidence. The static report (WP3) and the read-only status page (WP5 spec) cover the requirement.
- **Thermal re-modelling or battery runtime calculation:** an analysis task that needs measured data that does not exist yet (12 V supply rating, current). Not software.
- **CO2-burst/humidifier interlock redesign (plan.md:256):** a control-design change; WP2 notes it, and the decision is Ameer's.
- **More ML for mold (CNN training) here:** already owned by 07-mold-detection. Not duplicated.
- **Resolving the design conflicts (4 Dec brief vs 10-16 Dec, soil probe type, diode, pulse length, 1 vs 2 cameras):** people decisions. They stay listed in remaining.md for Marven/Ameer.
