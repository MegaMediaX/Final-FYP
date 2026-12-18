# Part 2. IoT architecture: boards to the Nitro laptop (and an optional VPS)

> **RECOMMENDATION, not implemented.** Nothing in this document exists as firmware, broker config or laptop code
> (see `mqtt-status.md`). Ameer owns the firmware; Marven/Ameer decide. Memory and latency numbers are **estimates**
> unless a source URL is given (sources in Appendix A). Details, configs and the ACL are in `appendix.md`.

## 1. Where we are (current path)

- **Sensor board (NodeMCU-32S)** prints `ALL`/`CTRL` text over USB serial every 5 s and takes single-letter commands
  (coded, seen on the bench; no log saved). The laptop parser `10-data-logging` reads saved captures.
- **Camera board** (NodeMCU-32S + 2 ESP32-CAM, OV2640): laptop sends `c`, gets `IMG CAMn <len>` + JPEG bytes over USB
  serial (coded; board OFF in the current build). `07-mold-detection/06-integration/frame_reader.py` turns that stream
  into `photos/CAMn_YYYYMMDD_HHMMSS.jpg` for the detector on the Nitro.
- **Wi-Fi design (`11-wifi-design/spec.md`)**: the sensor board joins Wi-Fi (or its own WPA2 AP) and serves read-only
  `GET /status` (JSON, schema `fyp-sensor-status/1`, ~630 B compact) and `GET /`. Network code runs in its own task on
  core 0; `loop()` never touches the network. Designed and mocked, not coded.
- **Hard rule kept everywhere below:** control (relays, rules, timers) runs on the sensor board alone and never waits
  on, or takes orders from, the network.

## 2. Options compared

| | A. HTTP pull (current spec) | B. MQTT, local broker on the Nitro | B'. MQTT, local broker on a Pi | C. MQTT via a VPS broker | D. Hybrid (recommended): B + HTTP page + serial, optional VPS bridge |
|---|---|---|---|---|---|
| Who starts the transfer | Laptop/phone polls the board | Board publishes; laptop subscribes | same as B | Board publishes to the Internet | Board publishes locally; laptop bridges out |
| Extra hardware cost vs $400 cap | $0 | $0 (Mosquitto is free; the Nitro already exists) | ~$95-110 locally (brief, `Ameer_Design_Brief:21`: Pi dropped for that price and SD-card risk) = 24-28 % of the cap | $0 hardware; VPS rent is recurring, outside the BOM (estimate a few $/month, unsourced) | $0 (VPS optional and outside BOM) |
| Works with no Internet | Yes | Yes (LAN only) | Yes | **No** | Yes; only the remote view stops |
| Works with laptop off | Phone page yes, logging no | Board control yes; telemetry lost unless buffered | Better (Pi is always-on) | Needs Internet instead | Phone page yes, board control yes |
| Board complexity | Low (2 GET routes) | Medium (client, reconnect, LWT) | Medium | High (TLS, clock, Internet path) | Medium (A + B in the same network task) |
| Laptop complexity | Poll loop | Broker + subscriber | Pi admin | Broker admin on a server | Broker + subscriber (+ bridge) |
| Presence/offline detection | Poll timeout | LWT + retained status | same | same, but Internet noise | LWT + retained status |
| Multiple viewers | Each polls the board (load on ESP32) | Broker fans out | same | same, remote | same |
| Main failure modes | Board busy with clients; DHCP IP change | Laptop asleep = broker gone; Wi-Fi loss | Pi SD card wear | ISP/VPS down; TLS/clock errors; exposure | Laptop down (logging stops, control unaffected) |
| Security surface | LAN, GET only | LAN broker port, needs auth+ACL | same | Internet-facing broker, needs TLS + certs | LAN broker; only the laptop speaks to the VPS, outbound |

Honest reading: for **one box**, option A already meets plan step 7. MQTT (B/D) adds push, a standard presence signal
(LWT), several viewers without loading the ESP32, and an easy path to remote viewing. It is a **stretch** on top of A,
not a replacement for it. Option C is rejected: it makes monitoring depend on the Internet and puts TLS on the board.

## 3. Recommended architecture (D, offline-first)

```
                     farm Wi-Fi (WPA2, isolated SSID; router or Nitro hotspot) -- no Internet needed
 +---------------------------+        MQTT 1883 (LAN only, user+pass, ACL)      +-------------------------------+
 | SENSOR ESP32 (NodeMCU-32S)|  -- publish telemetry/status/event ------------> | NITRO LAPTOP                  |
 |  core 1: loop() = control |                                                   |  Mosquitto (bound to LAN IP)  |
 |   (no network calls)      |  <-- phone/laptop GET /status, GET / (read-only)  |  subscriber -> CSV/JSONL log  |
 |  core 0: network task     |                                                   |   (+ schema check, stale flag)|
 |   HTTP + MQTT, snapshot   |  -- USB serial ALL/CTRL (kept, ground truth) ---> |  fyplog, molddet, viewer      |
 +---------------------------+                                                   |  publishes mold/result        |
 +---------------------------+                                                   |                               |
 | CAMERA BOARD + 2 ESP32-CAM|  -- USB serial CAPTURE/IMG (now) --------------> |  frame_reader -> photos/      |
 |  (later: HTTP snapshot)   |  <-- laptop GET /capture (option, Wi-Fi) ------- |  (laptop clock = timestamps)  |
 +---------------------------+                                                   +---------------+---------------+
                                                                                                 | OPTIONAL, outbound only
                                                                                                 v  WireGuard or TLS+client cert
                                                                               +-------------------------------+
                                                                               | VPS broker (read-only viewers)|
                                                                               | no path back to the boards    |
                                                                               +-------------------------------+
```

Why this shape for an FYP:
1. **Control never depends on the network**: same rules as the Wi-Fi spec (network task on core 0, `loop()` only
   copies a snapshot every 5 s, only `loop()` prints to serial).
2. **One payload, three transports**: the same `fyp-sensor-status/1` JSON is served on `GET /status` and published on
   MQTT; USB serial stays as the bench ground truth that `10-data-logging` already parses.
3. **The laptop is the hub** (broker, logger, detector, clock). It is already in the design (brief: "Laptop = server"),
   costs $0, and avoids the Pi the team dropped. Its weakness (sleep, power cuts) only stops logging, never control.
4. **The VPS is a mirror, not a hub**: the laptop's broker bridges selected topics *out*; nothing on the VPS can reach a
   board.

### 3.1 Topic tree (box id `box1`; all under `fyp/`)

| Topic | Publisher | QoS | Retain | Content / rate |
|---|---|---|---|---|
| `fyp/box1/sensor/telemetry` | sensor board | 0 | no | full status JSON, every 5 s (LAN); one every 60 s over the VPS bridge |
| `fyp/box1/sensor/status` | sensor board + LWT | 1 (0 with PubSubClient) | **yes** | `{"state":"online","boot_count":..,"reset_reason":..,"fw":..}` on connect; LWT `{"state":"offline"}` |
| `fyp/box1/sensor/event` | sensor board | 1 (0 with PubSubClient) | no | MODE change, `pump_blocked`, ERR on/off, reboot, NET change; max 10/min, coalesced |
| `fyp/box1/camera/status` | camera controller (if it gets Wi-Fi) or laptop on its behalf | 1 | yes | online/offline, last capture result |
| `fyp/box1/camera/event` | laptop | 1 | no | `{"cam":"CAM1","file":"CAM1_...jpg","bytes":..,"ok":true}` per capture (metadata only, **no image bytes**) |
| `fyp/box1/mold/result` | laptop (detector) | 1 | yes | detector summary (cell states, WATCH/ALERT), hourly |
| `fyp/box1/laptop/status` | laptop + LWT | 1 | yes | logger/detector heartbeat |
| `fyp/box1/+/cmd` | **nobody** | - | - | **reserved and denied by ACL for every user.** Boards do not subscribe to anything. |

**Decision on remote commands: recommended NO** for the FYP, over LAN or VPS. Reasons: (1) any non-`A` serial line
already forces MANUAL, which disables ERR cut-offs (review risk R1); a network path into that parser multiplies the risk;
(2) actuating relays remotely needs authentication, authorisation, replay protection and a safety review that the
team has no time to test; (3) the requirement is "report to the farmer", not remote control. If ever wanted: a separate
design, after firmware proposal 01, with a command allow-list, acknowledgements and local override.

### 3.2 Payload, QoS, retained, LWT, keep-alive
- **Payload**: reuse `11-wifi-design/status.schema.json` unchanged (compact ~630 B; examples 782-964 B pretty).
  `sample.time` stays `null`. Add nothing board-side; the laptop adds `rx_time` when it logs.
- **QoS**: telemetry QoS 0 (the next sample replaces a lost one; seq gaps measure loss). Status/event QoS 1 if the
  client supports it; **PubSubClient publishes QoS 0 only** (README), so with it the retained status + LWT carry presence.
- **Retain** only `status` topics and `mold/result` (a new viewer sees the latest state at once). Never retain telemetry.
- **LWT**: `fyp/box1/sensor/status` = `{"state":"offline"}`, retained. MQTT 3.1.1 publishes the Will when the link
  closes without DISCONNECT (sec. 3.1.2.5).
- **Keep-alive 15 s** on the LAN (PubSubClient default). The broker drops a silent client after 1.5 x keep-alive
  (MQTT 3.1.1 sec. 3.1.2.10), so "offline" shows within ~23 s. Bridge to VPS: 60 s.
- **Client ID** `box1-sensor`, `box1-camera`, `nitro`; clean session on boards.

### 3.3 Time stamps (no RTC on the sensor board; DS3231 on the camera board is OFF and not read)
Implications: (a) no board knows wall time, so **the laptop clock is the only time source**; the subscriber stamps
`rx_time` (UTC) and orders by (`boot_count`, `seq`); (b) image time = laptop time at receipt (as `frame_reader` already
does); (c) buffered/back-filled samples can only carry `uptime_s`, converted by the laptop from the boot anchor; (d) TLS
on a board could not check certificate dates without NTP (one more reason for no TLS on boards, section 5); (e) if the
laptop clock is wrong, every log is wrong: keep the Nitro on NTP when it has Internet and record the time source in the log.

### 3.4 Rates and sizes vs ESP32 RAM (estimates unless sourced)
- Rate: telemetry 1 per 5 s = ~0.13 KB/s; events max 10/min; status on change only. Downsample to 60 s for the VPS.
- Buffers: PubSubClient default max packet is **256 B** (README), so the ~630-960 B payload needs `setBufferSize(1280)`.
  ESP-IDF esp-mqtt default `buffer.size` is **1024 B** (docs), set ~1536 B. Use one static JSON buffer shared with
  `GET /status` (already 1 KB in the spec; raise to 1.25 KB).
- RAM: NodeMCU-32S has 520 KB SRAM (inbox datasheet). Estimate for MQTT client + buffers + task stack: ~8-15 KB on top
  of the ~40-60 KB Wi-Fi/lwIP already budgeted in the Wi-Fi spec. **To be measured** (`heap_free` before/after).

## 4. Camera image path

**Default: images do NOT go over MQTT.** A 640x480 JPEG is 8-17 KB as measured so far (camera datasheet sec. 8:
~11 KB/8 KB; archive sample photos 13-17 KB) and could reach ~20-60 KB with a wide-angle lens or a lower
`jpeg_quality` number (planning envelope, estimate). That is 20-200x the PubSubClient default packet and far over the
esp-mqtt default buffer; it would need large buffers or chunking, a lost QoS 0 message loses a whole image, a
persisting broker fills with blobs, and a VPS bridge would push every image through the uplink. MQTT carries only the
*metadata* (`camera/event`).

| Option | How | Pros | Cons | Status |
|---|---|---|---|---|
| I. Serial CAPTURE (now) | laptop sends `c`, reads `IMG` frames over USB | coded both ends; `frame_reader` tested; no Wi-Fi on cameras; laptop owns schedule + clock | USB cable to the camera board; 115200 baud ~11.5 KB/s, so ~1.5-5 s per image (computed); no checksum (SOI/EOI check in reader) | coded, not run with current firmware |
| II. Laptop pulls `GET /capture` from each ESP32-CAM over Wi-Fi | as esp32-camera examples | laptop still owns schedule and clock; no board clock needed; simple retry | each camera needs Wi-Fi, creds, its own power budget; controller board becomes unnecessary | design only |
| III. Board POSTs JPEG to a laptop HTTP endpoint | controller/camera pushes on its own schedule | works if the laptop is the passive side | board needs a schedule and time (none: DS3231 off); laptop must run an upload server with auth | design only |

Recommendation: **keep I for the FYP** (it is the only coded path). If the team moves cameras to Wi-Fi, prefer **II**
(pull) over III. Cadence hourly (design-v2), 2 cameras: worst case 2 x 60 KB x 24 = ~2.9 MB/day. Failure handling: up
to 3 retries with backoff (10 s, 30 s, 90 s); SOI/EOI check; a failed slot is logged as `camera/event {"ok":false}` and
the detector tolerates the gap; never overwrite the last good image.

## 5. Security (LAN first)
- No secrets in source: Wi-Fi and MQTT credentials in NVS (provisioning sketch) or a gitignored header, as in the
  Wi-Fi spec section 7. Never printed, never in `/status`.
- WPA2 (or WPA3 if all devices support it) on a dedicated SSID for the box; no open AP.
- Mosquitto 2.x: `allow_anonymous false` (the 2.x default when listeners are defined), `password_file` with **one user
  per device** (`box1-sensor`, `box1-camera`, `nitro`, `viewer`), `acl_file` so each device writes only its own
  subtree and **no one may write `+/cmd`**. Listener bound to the Nitro's LAN IP, not `0.0.0.0`.
- Laptop firewall (ufw): allow 1883 only from the box subnet; deny everything else inbound.
- **Never forward the broker port to the Internet.**
- TLS on the LAN: **not recommended for the boards in this FYP**. Cost per ESP-IDF docs: ~42 KB heap per TLS
  connection by default, ~22 KB with dynamic buffers; certificate date checks need a correct clock (NTP or the laptop),
  which the boards lack. The risk on an isolated WPA2 LAN with read-only data is low; say so in the report rather than
  claim "secure". If TLS is required anyway: own CA, pin it on the board (`broker.verification.certificate`), not the
  130+ root CA bundle (that bundle is for public servers).
- VPS (optional): only the laptop connects, outbound. Either a WireGuard tunnel (broker on the VPS listens only on the
  wg address) or a Mosquitto bridge over TLS 8883 with `bridge_cafile` and a client certificate
  (`require_certificate true`, `use_identity_as_username true` on the VPS). Bridge direction `out` only. Viewers on the
  VPS get read-only ACLs.

## 6. Offline behaviour
- **Wi-Fi down**: control unchanged; network task backs off (5 s doubling to 5 min, as the Wi-Fi spec). **Broker down**
  (laptop asleep): MQTT reconnect 2 s doubling to 60 s with jitter, only while Wi-Fi is up.
- **Store-and-forward**: the sensor board has no SD card. Option (recommended, small): a RAM ring of 60 one-minute
  averages (~6 KB, estimate) = last hour, republished with `"backfill":true` and `uptime_s` after reconnect. **Lost
  anyway**: anything older than the ring, everything at a reset (RAM is cleared), and all 5 s detail during an outage.
  Do not write telemetry to NVS/flash (wear, and flash writes can disturb DHT22 timing, spec F14). With esp-mqtt,
  bound the outbox (`outbox.limit`) so QoS 1 backlog cannot eat the heap.
- **Stale rules (laptop)**: telemetry older than 15 s (3 periods) = `stale`; retained status `offline` = board link
  down; both shown in the viewer. Matches the Wi-Fi spec's 15 s rule.
- **Watchdog**: as in the Wi-Fi spec F9/F10: the network task yields every pass; a hung network task may reset the
  board, so enable watchdogs only after firmware proposals 02/04/09 make a reset harmless.
- **USB serial** keeps logging whenever a cable is attached, so a Wi-Fi outage never leaves the bench without data.

## 7. Step-by-step plan (student team)

| Step | Work | Effort (est.) | Test point / pass |
|---|---|---|---|
| 0 | Answer the open questions (section 8); fix box id, SSID, who owns the broker | 1 h meeting | decisions written down |
| 1 | Nitro: install Mosquitto, config from appendix (listener on LAN IP, passwords, ACL), ufw rule | 0.5 day | anonymous connect refused; `viewer` cannot publish; nobody can publish `fyp/box1/sensor/cmd`; port closed from another subnet |
| 2 | Laptop subscriber (Python, paho-mqtt): validate against `status.schema.json`, write JSONL + CSV via the existing `wifimock` serial mapping, stale flag. First test it with a laptop-only fake publisher replaying `10-data-logging/sample/session_demo.log` | 1 day | 0 schema errors; seq gaps counted; stale after 15 s when the publisher stops |
| 3 | Board: implement the Wi-Fi spec (HTTP read-only) first | 1-2 days | spec tests T1-T11 pass |
| 4 | Board: add MQTT publish to the same network task (same snapshot, same JSON), LWT, retained status | 1 day | `heap_free` and stack high-water before/after; serial ALL/CTRL byte-identical; T3 loop time unchanged |
| 5 | Measure (see below), 24 h soak with router and laptop flaps | 1-2 days elapsed | no reboots (`boot_count` constant), heap flat, loss rate recorded |
| 6 (opt.) | Camera Wi-Fi pull (option II) | 1-2 days | 24 hourly captures, all SOI/EOI valid, failures logged |
| 7 (opt.) | VPS bridge out-only (WireGuard or TLS client cert) | 1 day | VPS viewer sees telemetry; a publish on the VPS never reaches the LAN |

**What to measure** (all on the laptop clock, no board clock needed): free heap before Wi-Fi, after Wi-Fi, after MQTT
connect, and its 24 h trend; network task stack high-water mark; publish-to-receive latency, measured as the laptop
time between the USB-serial `ALL` line and the MQTT message with the same `seq`; reconnect time after broker restart
and after router power-cycle; LWT time to `offline`; message loss (seq gaps per hour); DHT22 ERR rate with MQTT on vs off.

**Do not claim until measured**: any latency, loss or uptime figure; any heap/stack number; "real-time"; "secure"
(say "LAN-only, authenticated, ACL-restricted, unencrypted on LAN" if that is what was built); "remote monitoring"
unless step 7 was demonstrated; "works offline" beyond the tests actually run (T1/T2 and step 5 flaps).

## 8. Open questions for Ameer
1. Will the box have a router, or should the Nitro's hotspot host the Wi-Fi (brief open item 5)? This decides where
   the broker lives and its IP.
2. Is plan step 7 satisfied by the read-only HTTP page alone, with MQTT as a stretch, or do you want MQTT in the report?
3. Confirm: **no remote commands** over Wi-Fi/MQTT/VPS for the FYP.
4. Client library: PubSubClient (simple, QoS 0 publish only, unmaintained per its README) or the ESP-IDF esp-mqtt
   client (QoS 1, outbox; whether your Arduino-ESP32 core exposes it as `mqtt_client.h` is unverified here, please check)? Which core version do you build with (controller
   says 2.0.17)?
5. Camera path: keep USB serial CAPTURE (recommended), or move the ESP32-CAMs to Wi-Fi (brief) with laptop pull?
6. Is the laptop always on during the grow? If not, is losing logs while it sleeps acceptable, or do we add the 1 h RAM ring?
7. Is a VPS wanted at all (remote viewing for the demo)? If yes, who owns it and pays the monthly cost (outside the $400 BOM)?
8. Should the DS3231 be used at all? If the laptop is the time source, it can stay unused; if not, who sets it?
9. What did the older "MQTT API" in `/home/marven/Documents/final year project /` specify (not read here)? Should this
   design follow its topic names?
10. Telemetry rate: is every 5 s on the LAN fine, or publish every 30-60 s to save power and logs?
