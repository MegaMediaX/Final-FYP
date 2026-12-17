# WP5. Wi-Fi reporting design for the sensor ESP32 (plan step 7)

> **RECOMMENDATION for Ameer, who owns the firmware.** Nothing here was compiled, uploaded or run on a board.
> No firmware code is supplied: the code blocks are illustrative pseudocode only. Memory and timing numbers are
> estimates from general ESP32 Arduino-core experience and must be checked against Ameer's own build output and a
> bench measurement. The JSON format (`status.schema.json`) and the mock server (`mock/`) are tested on the laptop.

Date: 2026-12-17. Inputs (read only): `01-project-overview/overview.md`, `03-status-and-progress/status-2026-12-16.md`,
`04-remaining-work/remaining.md` and `software-scope-decision.md` (WP5), `05-research-findings/03-code-analysis.md`
(2.1-2.7, 5, 6), `08-control-sim/docs/findings.md` (R1-R4), `09-firmware-review/proposals/`,
`10-data-logging/docs/formats.md`.

## 1. Requirement and scope
- Project requirement: the chamber runs **offline** and **reports to the farmer over Wi-Fi** (overview.md, status.md).
- Today: no Wi-Fi code exists (03-code-analysis 2.7: zero hits for WiFi/http/mqtt/ssid). Step 7 is "Not started".
- This design: the sensor board shows its readings and relay states on a phone on the local network. It is
  **read-only**. Control stays 100 % local and never waits on the network.

| In scope | Out of scope (this phase) |
|---|---|
| Join farm Wi-Fi (STA), fallback access point (AP) | Any relay control or mode change over Wi-Fi |
| `GET /` status page, `GET /status` JSON | Cloud, MQTT broker, phone app, accounts, TLS |
| Credentials outside source code | Port forwarding / Internet exposure |
| Non-blocking Wi-Fi, reconnect backoff, watchdog note | OTA updates (possible later, needs its own review) |
| Same serial ALL/CTRL output as today | Camera board (no Wi-Fi role there) |

## 2. Architecture (recommended)

```
 sensor ESP32 (NodeMCU-32S)
 +-----------------------------------------------+
 | core 1: Arduino loop()  (unchanged control)   |
 |   sensors -> rules (1 s tick) -> relays       |
 |   every 5 s: print ALL + CTRL  (unchanged)    |
 |   every 5 s: copy values into SNAPSHOT  ------+---+  (one struct copy under a spinlock, ~1 us)
 +-----------------------------------------------+   |
 | core 0: network task (new, low priority)      |   |
 |   Wi-Fi STA/AP state machine, backoff         |<--+  reads SNAPSHOT only
 |   WebServer: GET / , GET /status              |
 +-----------------------------------------------+
        ^ local Wi-Fi only (farm router, or the board's own AP)
        | phone browser: http://<board-ip>/   or  laptop: wifimock poll -> fyplog
```

Rules that make it offline-safe:
1. `loop()` never calls a Wi-Fi or HTTP function. It only writes the snapshot.
2. The network task never writes a control variable, relay pin or the serial command buffer. It only reads the snapshot.
3. No `delay()` or `while (!connected)` anywhere in `loop()`. The network task may block; the control loop does not care.
4. Serial output (ALL, CTRL, MODE, CMD lines) is unchanged, so `10-data-logging` keeps working. One optional new
   line `NET,...` (section 6) is ignored by the current parser as noise. It must not contain `ALL,` `CTRL,` `MODE,` or `CMD,`.

Why a separate task on core 0 and not `server.handleClient()` in `loop()`: the core `WebServer` is synchronous. A slow
or stalled client can hold `handleClient()` for up to its send timeout (seconds). In `loop()` that would delay the
end of a 5 s pump pulse (line 409 ends the pulse from `loop()`), and the 1 s control tick. On core 0 the stall only
delays the web page. The ESP32 Wi-Fi stack already runs on core 0, so this adds no new core.

Fallback option (simpler, only if Ameer prefers): `handleClient()` in `loop()`, called at most every 50 ms, with
response under 1 KB and client timeout set low. Accept it only if the measured worst-case `loop()` time stays below
100 ms (see section 5 test T3). An async server library (ESPAsyncWebServer) also avoids blocking but adds a
third-party dependency; not needed for two small GET routes.

MQTT: optional later. It needs a broker and an always-on laptop or Pi; the schema below can be published as-is to a
topic like `fyp/sensor/status` with the same rules (network task only, retain off, no subscribe = no remote control).

## 3. Wi-Fi behaviour

### 3.1 State machine (network task)

| State | Entry | Action | Exit |
|---|---|---|---|
| `NO_CREDS` | boot, NVS has no SSID | start AP at once | - |
| `STA_CONNECTING` | boot with SSID, or retry timer | `WiFi.begin()` (non-blocking), wait in the task | connected -> `STA_UP`; 30 s no link -> `AP_UP` (first boot) or back off |
| `STA_UP` | got IP | start web server, print `NET,STA,...` once | link lost -> `STA_CONNECTING` with backoff |
| `AP_UP` | STA failed at boot, or no creds | `WIFI_AP_STA`: own AP + keep retrying STA in background | STA connects -> stop AP after 60 s with no AP client |

- Reconnect backoff: 5 s, 10 s, 20 s, 40 s, ... capped at 5 min; reset to 5 s after a stable 10 min link.
- AP: SSID `FYP-Mushroom-XXXX` (last 2 MAC bytes), **WPA2 with a password** (min 8 chars, from NVS), channel 1 or the
  STA channel, max 2 clients, IP 192.168.4.1. In AP_STA mode the AP follows the STA channel; STA scans briefly
  disturb AP clients. The 5 min backoff cap keeps that rare.
- Optional: mDNS name `mushroom.local`. Many Android phones do not resolve mDNS, so the IP line on serial and a DHCP
  reservation on the router are the reliable way to find the board.
- No NTP by default (offline requirement, and the board has no RTC; the DS3231 is on the camera board). `sample.time`
  is `null`. Age and uptime need no clock.

### 3.2 Illustrative pseudocode (NOT firmware, not compiled)

```text
// --- loop() on core 1: only this is added ---
every 5 s, right after printing ALL and CTRL:
    enter spinlock
        snapshot = { values exactly as printed, relay states, mode, fanWhy, millis() }
        snapshot.seq += 1
    exit spinlock

// --- network task on core 0, priority 1 ---
task net():
    creds = nvs_read("wifi")                  // ssid, pass, ap_pass; never in source
    state = creds.ssid ? STA_CONNECTING : NO_CREDS
    forever:
        run state machine (3.1), using millis() timers, never touching relays
        if server started: server.handleClient()     // blocks only this task
        feed this task's watchdog; sleep 10 ms

handler GET /status:
    copy = read snapshot under spinlock      // copy first, format outside the lock
    age = (millis() - copy.taken_ms) / 1000
    snprintf(json_buf[1024], ...)            // static buffer, no String, no heap growth
    send 200 application/json, Cache-Control: no-store
handler GET /   : same copy -> small HTML table, <meta refresh=5>, no script, no form
any other path  : 404.   any method but GET/HEAD: 405.
```

## 4. Status JSON (`status.schema.json`, schema id `fyp-sensor-status/1`)
Examples: `examples/01..06-*.json` (built from WP1 states: normal AUTO; S1 MANUAL after `H0` with DHT22 + DS18B20 ERR;
S4 CO2 ERR with fans on RH; boot after brown-out with CO2 warm-up and cooler already on (R4); stale; no snapshot yet).
Compact size of every example is about 630 bytes or less, under the 1024-byte buffer (test `test_example_fits_board_buffer`).

| Block | Content |
|---|---|
| `schema`, `source` | version string; `board` or `mock-*` |
| `device` | `uptime_s`, `boot_count` (NVS counter), `reset_reason` (`esp_reset_reason()`), `heap_free`, `fw` |
| `net` | `mode` STA/AP, `rssi_dbm` |
| `sample` | `seq` (snapshots since boot, 0 = none yet), `age_s`, `stale` (age > 15 s or seq 0), `time` (null) |
| `sensors` | t1, t2, tavg, airT, rh, soil1, soil2, soil, co2 (number or null = ERR), co2warm (bool) |
| `sensor_err` | list of the sensor keys that are ERR |
| `control` | mode, fan, hum, cool, pump (bool), fanWhy, temp_ctrl and temp_src (airT, else tavg: the cooler rule) |
| `alerts` | codes STALE, MANUAL_MODE (alarm), SENSOR_ERR, CO2_HIGH, T_HIGH, T_LOW (warn), CO2_WARMUP, RH_HIGH, RH_LOW (info) |

Why `boot_count` and `reset_reason`: WP1 showed that resets are the main hazard today (R2 pump pulse per reset, R4
cooler cycling per reset, proposal 09 CO2 warm-up). Wi-Fi adds current peaks that make brown-outs more likely, so the
farmer page must show when the board restarts. One NVS write per boot is negligible flash wear.

Alert thresholds are display only (targets 18-25 C, 85-90 % RH, CO2 1000 ppm); they never drive a relay. CO2_HIGH is
suppressed during warm-up. MANUAL_MODE is an alarm because MANUAL skips every ERR cut-off and min-time rule (R1).

## 5. Memory and timing impact (estimates, to be confirmed by Ameer)

| Item | Today | With this design (estimate) | How to confirm |
|---|---|---|---|
| Flash (program) | small sketch, well under 1 MB | + about 0.5-0.7 MB for WiFi + WebServer libraries; fits the default 1.2 MB app partition | Arduino IDE "Sketch uses ... bytes" |
| RAM (heap) | most of ~300 KB free | Wi-Fi/lwIP take about 40-60 KB; network task stack 4-6 KB; JSON buffer 1 KB static; snapshot ~80 B | `heap_free` in `/status`, watch it over 24 h: it must not trend down |
| `loop()` cost | sensors + rules | + one struct copy every 5 s (microseconds) | T3 below |
| 1 s control tick | millis-based | unchanged; core 1 is not shared with Wi-Fi | T3 |
| 5 s serial print | ALL + CTRL | unchanged text; NET line only on link change | compare captures with `10-data-logging` |
| Supply | relays + sensors | Wi-Fi TX peaks of a few hundred mA on 3.3 V | T5 (brown-out) |

Pins: ADC2 cannot be read while Wi-Fi is on. The soil probes use GPIO34/35 (ADC1), so they are fine. GPIO25/26/27
(ADC2 pins) are used as digital outputs/inputs only (cooler relay, soil VCC, DHT22), which Wi-Fi does not affect.
Checked against 03-code-analysis 2.1; Ameer should re-check if pins change.

Bench tests for Ameer (after implementing, one step at a time as in his plan):
- T1. Router off at boot: control starts normally, relays follow AUTO rules, AP appears within ~30 s.
- T2. Router switched off and on during a run: no reset, no gap in ALL/CTRL lines, reconnect within the backoff time.
- T3. Measure the longest `loop()` iteration (micros() max, printed once per minute) with a phone refreshing the page
  every second for 10 min. Target: unchanged from no-Wi-Fi build, and always below 100 ms.
- T4. `curl -X POST http://<ip>/status` returns 405; any other path 404; relays unchanged.
- T5. Run 1 h with Wi-Fi on and relays switching: `boot_count` must not increase, `reset_reason` stays POWERON.
- T6. 24 h run: `heap_free` stable (no downward trend), page still answers.

## 6. Mapping from the serial lines to the JSON
Serial format from `10-data-logging/docs/formats.md`. The JSON keeps the serial key names so the mapping is 1:1, and
`mock/wifimock/serialmap.py` converts back losslessly (tested by round trip through the 10-data-logging parser).

| Serial | JSON | Rule |
|---|---|---|
| `ALL,t1=21.38` (%.2f) | `sensors.t1: 21.38` | number, same decimals |
| `t2`, `tavg` (%.2f) | `sensors.t2`, `sensors.tavg` | same |
| `airT=20.3`, `rh=58.1` (%.1f) | `sensors.airT`, `sensors.rh` | same |
| `soil1`, `soil2`, `soil` (%d) | `sensors.soil1/2`, `sensors.soil` | integer |
| `co2=970` (%d) | `sensors.co2: 970` | integer |
| any value `ERR` | `null` and key listed in `sensor_err` | never 0, never a string |
| `co2warm=0/1` | `sensors.co2warm: false/true` | boolean |
| `CTRL,mode=AUTO/MANUAL` | `control.mode` | same string |
| `fan,hum,cool,pump=0/1` | `control.fan` ... `control.pump` | boolean |
| `fanWhy=-/CO2/RH/CO2+RH` | `control.fanWhy` | same string |
| (not printed) | `control.temp_ctrl`, `temp_src` | airT if valid, else tavg, else null (line 429 rule) |
| `MODE,...`, `CMD,unknown=...` | not in JSON | events, not state; the next snapshot shows `mode` |
| boot banner | `device.boot_count`, `uptime_s`, `seq` restart | |
| new optional `NET,STA,ip=192.168.1.23,rssi=-61` / `NET,AP,ip=192.168.4.1` | `net.*` | printed on link change only |

The board takes the JSON values from the same variables it prints, at the same moment, so the page and the serial
log never disagree.

## 7. Security (local network only)
- **No secrets in code.** SSID, Wi-Fi password and AP password live in NVS (`Preferences`, namespace `wifi`). They are
  written once by a separate small provisioning sketch, or by a gitignored `wifi_secrets.h` that is never zipped or
  pushed. Not via the existing serial command parser: any line other than `A` puts the board in MANUAL (R1) and the
  buffer holds only 7 characters.
- Passwords are never printed on serial and never returned in `/status`.
- **No remote control.** Only GET/HEAD on two paths. No route reaches the serial command handler or a relay pin.
  This removes the need for login: the data (temperature, humidity) is low-sensitivity. Plain HTTP is accepted for a
  read-only page on the local network; TLS on the ESP32 would cost RAM for no control benefit.
- **Local only.** No port forwarding, no cloud, no outbound connection (no NTP, no telemetry). AP uses WPA2.
- Page: no JavaScript, no forms, no external fonts or CDNs, `Content-Security-Policy: default-src 'none'`,
  `Cache-Control: no-store`, no CORS header (other sites cannot read the JSON from a browser).
- Values in the HTML are numbers and fixed words only; any text field (e.g. `fw`) is escaped.

## 8. Failure modes

| # | Failure | Effect on control | Visible to farmer | Design response |
|---|---|---|---|---|
| F1 | Router off / wrong password | none | page unreachable on STA; AP appears | AP fallback after 30 s, STA retried with backoff |
| F2 | Link drops during run | none | page stops; on return `age_s` small again | reconnect backoff, no reset |
| F3 | Slow or stuck client | none (core 0 only) | page slow | client timeout, max 2 AP clients, small replies |
| F4 | Sensor cycle stops (stuck state machine) | rules use last values (existing behaviour) | `stale: true`, STALE alarm | stale after 15 s, from snapshot age |
| F5 | Sensor ERR | existing ERR rules (only partly fail-safe, R3) | `null` + `sensor_err` + SENSOR_ERR | none new; see proposal 03 |
| F6 | Board in MANUAL (stray serial line, `H0`) | rules and ERR cut-offs off (R1) | MANUAL_MODE alarm | page makes the hidden MANUAL visible; fix is proposal 01 |
| F7 | Brown-out from Wi-Fi TX peaks + relay switching | reset: relays drop, pump pulse (R2), cooler cycle (R4), CO2 warm-up again | `boot_count` up, `reset_reason: BROWNOUT` | check 3.3 V/5 V supply, bulk capacitor; `WiFi.setTxPower()` lower if near router; apply proposals 02, 04, 09 **before** enabling Wi-Fi |
| F8 | Heap leak in network code | eventual crash/reset (F7 effects) | `heap_free` trend | static buffers, no `String` concatenation per request, T6 |
| F9 | Network task hangs | none | page dead | task watchdog on the network task; recovery = restart task, not the board |
| F10 | Control loop hangs | relays frozen (already true today) | page shows stale | task watchdog on `loop()` (10 s) resets the board; only safe once proposals 02/04 stop reset side-effects |
| F11 | Someone on the LAN sends POST or odd paths | none | - | 405 / 404, no write routes exist |
| F12 | Phone caches old page | none | old numbers | `no-store`, age shown on the page |
| F13 | DHCP gives a new IP | none | bookmark breaks | DHCP reservation, NET line on serial, optional mDNS |

Watchdog note: a watchdog reset is better than a hung controller, but with today's firmware every reset waters the
casing (R2) and can cycle the cooler (R4). Enable the `loop()` watchdog only together with proposals 02 and 04.

## 9. Review checklist (offline-safe rules)
- [ ] `loop()` contains no WiFi/WebServer/HTTP call and no new `delay()`.
- [ ] Network code never writes a relay pin, `manualMode`, a timer, or the serial buffer.
- [ ] Snapshot copied under a spinlock in both directions; JSON formatted outside the lock.
- [ ] Only GET/HEAD on `/` and `/status`; everything else 404/405.
- [ ] No SSID/password string in any source file or commit; `wifi_secrets.h` (if used) is gitignored.
- [ ] Serial ALL/CTRL output byte-identical to the current firmware (diff a capture, or run `10-data-logging`).
- [ ] Router-off boot (T1) and router-flap (T2) pass with relays behaving as in the no-Wi-Fi build.
- [ ] Worst-case `loop()` time measured (T3) and recorded.
- [ ] `/status` output validates against `status.schema.json` (save one with curl, validate on the laptop).

## 10. What was tested here (laptop only)
- `status.schema.json` (JSON Schema 2020-12) validates the 6 examples and rejects 10 malformed payloads.
- `mock/` stdlib-only server on 127.0.0.1 serves the JSON and the page from a replayed serial log (parsed with the
  10-data-logging parser, imported read-only) or synthetic data. Stale flag, ERR fields, 404/405, loopback-only binding,
  HTML escaping and the serial round trip are tested (99 tests, 99 % coverage). See `INDEX.md` for commands.
- Not tested: anything on the ESP32. All numbers in section 5 are estimates.
