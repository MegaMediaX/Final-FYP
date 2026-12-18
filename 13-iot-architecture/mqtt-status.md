# Part 1. MQTT and data-path status (what exists, what does not)

Date: 2026-12-18. Method: read-only `grep`/Read over all of `Final-FYP/` (virtual envs excluded), including
`00-inbox-raw/` (the five .md files and `extracted/Fyp-balamand/`: 18 .ino, 6 .py, 2 .html, 11 .md, 1 .txt).
The 29 PDFs and 12 DOCX in the inbox were converted to plain text in a scratch folder outside the project and searched
there; nothing in `00-inbox-raw/` was edited, run or built. Search terms: mqtt, mosquitto, broker, PubSubClient,
esp-mqtt / esp_mqtt, WiFi / Wi-Fi, WiFi.h, HTTPClient, WebServer, http, ESP-NOW / esp_now, websocket, udp, tcp, ntp,
ssid, plus every `#include` and Python `import` line.

Status levels used: **designed** (a written design only) / **mocked** (laptop-side simulation, tested) /
**coded** (code exists for the real device, not proven on it) / **hardware-tested** (seen working on the real board).

## 1. MQTT: plain answer

**No MQTT exists anywhere in Final-FYP or in Ameer's received files.** There is no broker, no topic list, no client code
on any ESP32 and no MQTT code on the laptop.

| Item | Exists? | Evidence |
|---|---|---|
| MQTT client on the sensor ESP32 | No | `automatic_control_code.ino:43-45` includes only OneWire, DallasTemperature and DHT. No sketch includes WiFi.h or PubSubClient (the `#include` list of all 18 .ino files has no network header). |
| MQTT client on the camera board / ESP32-CAMs | No | `camerascode_camera.ino:12` includes only `esp_camera.h`; `camerascode_controller.ino` has no includes and talks UART only (lines 20-26, 99-101). |
| Broker (Mosquitto or other) | No | No config, script or doc mentions one. Zero hits for mosquitto. |
| Topic tree | No | Only one suggested topic in a design note: `fyp/sensor/status` (`11-wifi-design/spec.md:72-73`, "optional later"). |
| Laptop-side MQTT subscriber | No | The only Python imports in the inbox are `serial`, `argparse`, `os`, `time`, `docx` (`save_photos.py:12-16`, `live_view.py:15-19`, `pump_report.py:1-5`). Final-FYP Python uses `http.server`/`urllib` in the Wi-Fi mock only. |
| Any written MQTT decision | Only "optional / not now" | `04-remaining-work/software-scope-decision.md:57,92` (MQTT broker setup skipped); `11-wifi-design/spec.md:22` (MQTT out of scope); `11-wifi-design/open-questions.md:12` (Q10 "MQTT later?"). |
| Earlier code review | Confirms zero | `05-research-findings/03-code-analysis.md:83` ("A grep for wifi, WiFi.h, http, mqtt, ssid ... returned zero hits"), `:147` (step 7 "Nothing"). |

Older folder: `/home/marven/Documents/final year project /` exists. `INDEX.md:43` says it holds a Smart Mushroom Farm
project with a thesis, roadmaps for 4 engineers, an "MQTT API" and an ESP32 wiring diagram, possibly the same project.
**It was not opened or read** (out of scope by Marven's instruction). Whether its "MQTT API" is code, a document or a
plan is unknown here.

## 2. Wi-Fi, HTTP, ESP-NOW, Bluetooth

| Item | Exists? | Evidence |
|---|---|---|
| Wi-Fi code on any board | No | Zero hits for `WiFi.`/`wifi` in .ino/.py/.html. Wi-Fi appears only as a requirement: `status.md:7` ("report to the farmer over Wi-Fi"), `status.md:38` (step 7 not started), `plan.md:7,23` (step 7 "Not started"), `hardware.md:9` (sensor board role "Sensing, control, Wi-Fi"). |
| HTTP server/client on a board | No | No WebServer/HTTPClient include anywhere. |
| HTTP on the laptop | Mock only | `11-wifi-design/mock/wifimock/server.py:10-16,112-116` (stdlib `ThreadingHTTPServer`, binds 127.0.0.1 only); poll client `cli.py:13-16,67`. |
| ESP-NOW | No | Zero hits in code and docs. |
| Bluetooth / BLE | No | Only the datasheet line "Bluetooth 4.2 + BLE (not used here)" (NodeMCU-32S data sheet PDF, specs table). |
| Wi-Fi camera upload | Design intent only, older | `Ameer_Design_Brief_2026-12-04.md:19` ("ESP32-CAM ... uploads JPEGs over a local WiFi network (no internet) to a laptop"). The later build is wired UART (`hardware.md:88`). The choice is still open: `00_Summary_and_Rebuild_Plan.md:27`, `Claude_Design_Review.md:37,66`. |
| Wi-Fi-related pin care | Yes (hardware note) | Soil probes on ADC1 so they work with Wi-Fi on: `soil_moisture_sensor_code.ino:10`, sensor wiring schematic PDF ("Analog inputs use ADC1 pins ... still work when Wi-Fi is on"). |
| Sensor board to camera board link | No | `03-code-analysis.md:149` ("none; boards are separate"). |
| NTP / wall clock on a board | No | No NTP code. The sensor board has no RTC. The DS3231 is on the camera board, is "kept out of this sketch" (`camerascode_controller.ino:8`), and the camera board is OFF in the current build (`hardware.md:88`, `status.md:39`). DS3231 is read only by a wiring-test sketch (`Claude_Wiring_Test_Camera_ESP32.ino:66-97`). |

## 3. The data paths that actually exist today

| # | Path | Format | Board side | Laptop side | Level |
|---|---|---|---|---|---|
| P1 | Sensor board -> laptop, USB serial 115200 | Text, every 5 s: `ALL,t1=..,t2=..,tavg=..,airT=..,rh=..,soil1=..,soil2=..,soil=..,co2=..,co2warm=0/1` then `CTRL,mode=..,fan,hum,cool,pump=0/1,fanWhy=..`; plus `MODE,...`, `CMD,unknown=...`, boot banner. No timestamp. (`10-data-logging/docs/formats.md`) | **coded** (`automatic_control_code.ino:480-489, 504-518`); **seen on the bench**: `status.md:29` reports serial output at 14:07 with mode AUTO. No saved log was received. | Parser/checks/plots `10-data-logging/` **coded and tested on synthetic logs only** (102 tests). Never run on a real capture. | hardware-tested on the board side (observation only, no log); laptop side tested on synthetic data |
| P2 | Laptop -> sensor board, serial commands | `A`, `F1/F0`, `H1/H0`, `C1/C0`, `P`, `P0`, `P<n>`; 7-char buffer; any non-`A` line sets MANUAL | **coded** (`automatic_control_code.ino:443-463`); `H0` used in 15-16 Dec tests (`software.md:37`) | typed by hand in a serial monitor | hardware-tested (by hand) |
| P3 | Camera board CAPTURE protocol, USB serial 115200 | Laptop sends `c`; controller prints `CAPTURE START`, per camera `IMG CAMn <len>\n` + `<len>` raw JPEG bytes + `DONE CAMn\n`, or `ERROR CAMn ...`; then `CAPTURE END`. Controller <-> camera: `CAPTURE\n` -> `CAPTURE_OK,<len>\n` + bytes, or `CAPTURE_FAIL`. No checksum. | **coded** (`camerascode_controller.ino:46-95, 99-115`; `camerascode_camera.ino:5-6, 58-60, 78-107`). VGA 640x480, `jpeg_quality=12`. Not run with the current camera firmware; camera board OFF (`status.md:24,39`). An earlier build passed a photo-pair test (`07-mold-detection/00-requirements/requirements.md:45`, citing the camera datasheet sec. 8: about 11 KB / 8 KB per frame). | Ameer's `save_photos.py`/`live_view.py` (**coded**, pyserial, `serial.Serial(port,115200,timeout=5)` at `save_photos.py:21`). Our `07-mold-detection/06-integration/frame_reader.py` (**coded and tested on fake byte streams**, 48 tests, refuses real serial devices, `frame_reader.py:264`). | coded; an earlier variant hardware-tested; current version not |
| P4 | Sensor board Wi-Fi read-only HTTP `GET /status` (JSON, schema `fyp-sensor-status/1`) and `GET /` | `11-wifi-design/status.schema.json`, 7 examples, 782-964 bytes pretty-printed, about 630 bytes compact (`spec.md:140`) | **designed only** (`11-wifi-design/spec.md`), no firmware | **mocked**: `wifimock` serves and polls JSON on 127.0.0.1 (127 tests); round trip into the 10-data-logging parser works | designed + mocked |
| P5 | MQTT (any) | none | none | none | **does not exist** |
| P6 | Camera over Wi-Fi | none | none | none | brief intent only (`Ameer_Design_Brief:19`) |

## 4. Summary in one paragraph
The only working links are USB serial: the sensor board's ALL/CTRL text (seen on the bench, no log saved) and the camera
board's CAPTURE/IMG byte protocol (coded, current version not run; board switched off). Wi-Fi exists as a tested design
and laptop mock for a read-only HTTP status page, not as firmware. MQTT, ESP-NOW, NTP and any board-to-board link do not
exist in any form. The older folder may contain an "MQTT API" but was deliberately not read.
