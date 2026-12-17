# Independent review of 11-wifi-design (Opus, 2026-12-18)

Scope: `spec.md`, `open-questions.md`, `status.schema.json`, `examples/`, `mock/` and `tests/`. I ran the existing test suite with its own venv (`.venv/bin/python -I -m pytest -q -p no:cacheprovider`: 99 passed). No board, no serial port, no outbound network. No file was edited except this one.

## What is sound
- The core rule holds: no Wi-Fi or HTTP call in `loop()`, a separate network task on core 0, and a snapshot copied under a spinlock every 5 s. A slow client cannot delay the pump-pulse end (line 409) or the 1 s tick. The fallback option (`handleClient()` in `loop()`) is correctly gated on a measured worst case (T3).
- Read-only: GET/HEAD on two paths, no route reaches the serial parser or a relay. Secrets are kept out of source. No outbound traffic and no cloud.
- The ADC2 claim is correct. GPIO34/35 are ADC1. GPIO25/26/27 are ADC2 pins but are used only as digital pins, which Wi-Fi does not affect.
- The flash estimate (+0.5-0.7 MB, fits the default 1.2 MB app partition) and the heap estimate (Wi-Fi/lwIP 40-60 KB, about 180 KB left) are plausible for arduino-esp32 2.0.x with WebServer. Both are labelled as estimates with a way to confirm them.
- The brown-out reasoning is sound: TX peaks of a few hundred mA, and the advice to apply 02/04/09 first and to enable the loop watchdog only after 02/04.
- Mock: `make_server` raises on any host other than `127.0.0.1`, which is tested for `0.0.0.0`, `::`, empty and a LAN IP. Other methods get 405 with `Allow`. Internal errors are not leaked (500 with a generic body, details logged locally). HTML output is escaped.
- All 6 examples validate. Their compact JSON is 528-627 B and their HTML page is under 0.92 KB. Uptime, seq and age agree with each other in every example.

## Findings (severity-ranked)

### High
**H1. A `NET,...` line printed from the network task can split an `ALL` line.** The firmware builds the `ALL` line from about 12 separate `Serial.print`/`printf` calls (lines 504-516). The UART lock in arduino-esp32 is held per call, not per line, so a `NET,...` line printed from core 0 can land in the middle of an `ALL` line. That corrupts the record that `10-data-logging` parses. This breaks the spec's own promise of "byte-identical ALL/CTRL output" (section 9).
*Correction:* only `loop()` prints to Serial. The network task sets a pending-event field in a small struct guarded by the same spinlock (state, IP, RSSI), and `loop()` prints the `NET,` line between summaries. Also require Core Debug Level "None", so Wi-Fi and WebServer log output cannot interleave either. Add to T2: diff a serial capture taken during router flaps against the parser (no `unknown` or `malformed` rows).

**H2. The AP password for the first boot is undefined.** The `NO_CREDS` state says "start AP at once", but `ap_pass` is also read from NVS, and NVS is empty at first boot or after an "Erase all flash" upload. The spec does not say what happens then. In practice that ends as an open AP or a hard-coded default password, which defeats "AP uses WPA2" in section 7.
*Correction:* state it explicitly. Either (a) no AP is started until a password of at least 8 characters has been provisioned, and serial prints `NET,NO_AP,reason=no_ap_pass`; or (b) on first boot a random per-device password is generated with `esp_random`, stored in NVS and printed once on serial. Never a constant in source. Add the case to F1 and T1.

### Medium
**M1. Missing failure mode: sensor timing with Wi-Fi active.** On ESP32, DHT22 reads are known to fail more often with Wi-Fi on, and ADC1 readings get noisier. DHT22 reads are bit-banged and sensitive to interrupt and cache stalls, for example from flash/NVS access. Each DHT ERR forces the humidifier off and moves the cooler to the DS18B20 backup (lines 424, 429). Add this as F14 and add a test: count `airT=ERR` lines per hour, and the soil-value spread, with Wi-Fi on versus off.

**M2. F9 is optimistic.** "Recovery = restart task, not the board" assumes a hung network task can be killed and restarted safely. A task blocked inside lwIP or WiFi calls can hold stack locks. If the task stops yielding, the default idle-task watchdog on CPU0 may also reset the whole board, depending on core version and sdkconfig. *Correction:* say that a hang of the network task may reset the board. Require a yield on every pass (the 10 ms sleep). Check the TWDT settings for the core version in open question 11. Rely on proposals 02/04/09 to make that reset harmless.

**M3. A NaN must become JSON `null`, and truncation must be checked.** The pseudocode `snprintf`s floats. `%f` of NaN prints `nan`, which is invalid JSON, and the mapping table promises `null`. *Correction:* each float goes through an `isnan` check and the literal `null` is written. Check the return value of `snprintf` against the buffer size and answer 500 on overflow. The current maximum is about 850 B with every compatible alert, close to 1024.

**M4. Network task stack of 4-6 KB is likely tight.** `snprintf` with `%f`, the WebServer request parsing and Wi-Fi event callbacks together can exceed 4 KB. *Correction:* start at 8 KB, report `uxTaskGetStackHighWaterMark` in `/status` (or once on serial), and trim after T6.

**M5. The alerts do not cover the hazards the spec itself names.** Section 4 says resets are the main hazard, but there is no alert for a recent reboot. The new `WARN,` lines from 09-firmware-review proposals 03 (`unused_inputs`) and 08 (`pump_blocked`) are not mapped either. Section 6 only lists `MODE`/`CMD` as "events, not state".
*Correction:* add a `REBOOTED` warn alert (uptime < 10 min, or `boot_count` changed since the last poll on the client side), a `PUMP_BLOCKED` alarm, and a `soil_probe_fault` warn alert if the per-probe fault from the firmware review is adopted. Keep the last WARN state in the snapshot.

### Low
- **L1. Schema naming.** `$id` is `urn:fyp:sensor-board:status:1`, while INDEX.md calls the schema id `fyp-sensor-status/1` (that is the `schema` const). The schema description points to "spec.md section 7" for the key mapping; it is section 6.
- **L2. The schema does not enforce its own rules.** `sensor_err` against null values, `stale` against `age_s > 15 || seq == 0`, "control null only when seq = 0", and unique alert codes are all unchecked. `co2` has no maximum, though the firmware caps it at 10000. Either add `if/then` rules or say in the description that a validator does not check these.
- **L3. Example 06.** It has `source: "board"` but `reset_reason`, `heap_free` and `fw` are null. A real board knows these before its first snapshot. Fill them in, or mark the example as the mock's `empty_status`. `net.mode: AP` at 2 s uptime implies the `NO_CREDS` case; say so.
- **L4. Examples 02 and 04 show baseline firmware behaviour.** Example 02 has the cooler ON in MANUAL with no temperature, and example 04 has the cooler ON 15 s after a brown-out. Label both "current firmware (before proposals 01/04)" so they are not read as the target.
- **L5. Mock `poll`.** It checks that the URL is loopback, but `urllib.request.urlopen` follows redirects and honours `HTTP_PROXY`, so a redirect or a proxy setting could send the request off-host. Build an opener with `ProxyHandler({})` and a no-redirect handler.
- **L6. Spec and mock security headers differ.** The spec says CSP `default-src 'none'`; the mock adds `style-src 'unsafe-inline'`. Pick one. Optional: check the `Host` header against the board IP or `mushroom.local` to block DNS-rebinding reads. The data is low-sensitivity.
- **L7. Order in `setup()`.** The NVS `boot_count` write and the Wi-Fi task start must come after `ctrlBegin()`, so relays are OFF first. Put this in the checklist.

## Verdict
The design is sound and keeps the control loop safe from the network. The mock is loopback-only, as claimed. Fix H1 (only `loop()` prints) and H2 (first-boot AP password) before giving the spec to Ameer, and add M1-M5 as short spec edits. No schema change is needed apart from the optional L1-L2 tidy-ups and the new alert codes (M5).

## Review fixes applied (2026-12-18)

Spec/schema/mock only. Nothing was run on a board, no serial port opened, mock still binds 127.0.0.1. Tests written first
(25 failed before the change), then: **127 passed, 99 % coverage** (`status.py` 99 %, all other mock modules 100 %, `__main__.py` not run).

| Finding | Status | Where | Test |
|---|---|---|---|
| H1 only `loop()` prints; NET via queue | Applied (spec) | spec 2 rule 4, 3.2 pseudocode, 6 mapping, F15, checklist 9 | bench T7 (serial capture vs parser) |
| H2 AP credentials | Applied (spec): no stored password = AP off (`NET,NO_AP,reason=no_ap_pass`), never open, no default | spec 3.1, 7, F1, checklist, open questions 12 | bench T8 |
| M1 DHT22 errors with Wi-Fi | Applied (spec): F14 | spec 8, 5 | bench T9 |
| M2 hung network task | Applied (spec): watchdog-safe plan, hang may reset the board | F9, open question 13 | bench T11 |
| M3 NaN -> `null`, snprintf check | Applied: schema text, spec pseudocode and mapping, mock `_clean` + `allow_nan=False` (500 instead of invalid JSON) | `status.py`, `server.py`, `cli.py`, `status.schema.json` | 14 new tests (failing first), incl. server 500 on NaN; bench T10 |
| M4 task stack | Applied (spec): start 8 KB, labelled estimate, report high-water mark | spec 5 | bench T6 |
| M5 reboot / blocked-pump alerts | Applied: `REBOOTED` (uptime < 600 s or `boot_count` change; alarm for abnormal `reset_reason`), `PUMP_BLOCKED` alarm, `control.pump_blocked` (required), example 07 | schema, `status.py`, `examples.py`, examples | 12 new tests plus schema negative cases |
| M5 `soil_probe_fault` | Deferred: reserved until proposal 03 per-probe fault is adopted | spec 4 | - |
| L1 schema section ref (7 -> 6) | Applied | schema description | - |
| L7 setup order (relays OFF first) | Applied | checklist 9 | - |
| L2-L6 | Not done (out of the requested scope) | - | - |
