# Appendix to iot-architecture.md (details, configs, sources)

All configs below are **illustrative, not installed or tested**. Nothing was set up on the Nitro or any VPS.

## A. Sources actually fetched (2026-12-18)

| # | Source | What was taken from it |
|---|---|---|
| S1 | MQTT 3.1.1 OASIS standard, https://docs.oasis-open.org/mqtt/mqtt/v3.1.1/os/mqtt-v3.1.1-os.html | Keep Alive: server disconnects after 1.5 x keep-alive with no packet (sec. 3.1.2.10, MQTT-3.1.2-24); Will published when the connection closes without DISCONNECT (3.1.2.5, MQTT-3.1.2-8), discarded on DISCONNECT (3.14.4); retained message stored and last one sent to new subscribers, zero-length retained payload clears it (3.3.1.3) |
| S2 | Mosquitto `mosquitto.conf(5)`, https://mosquitto.org/man/mosquitto-conf-5.html | `listener <port> [bind address]`; `allow_anonymous` defaults to false (true only for local connections when no listener is defined); `password_file`; `acl_file` with `topic`/`user`/`pattern` lines and `%c`/`%u`; `persistence` default false; `max_queued_messages` default 1000; `cafile`/`certfile`/`keyfile`; `require_certificate`; `use_identity_as_username`; bridge `connection`, `address`, `topic <pattern> [out|in|both] qos local-prefix remote-prefix` (default direction out, QoS 0), `bridge_cafile`. password_file/acl_file are marked deprecated in favour of plugins but still documented |
| S3 | PubSubClient README, https://github.com/knolleary/pubsubclient | publishes QoS 0 only, subscribes QoS 0/1; max packet 256 B by default, `setBufferSize()`; keep-alive 15 s default, `setKeepAlive()`; MQTT 3.1.1; README says the library is no longer maintained |
| S4 | ESP-MQTT docs, https://docs.espressif.com/projects/esp-mqtt/en/latest/ | `keepalive` default 120 s; `reconnect_timeout_ms` 10000; `timeout_ms` 10000; `buffer.size` 1024 B (out defaults to same); QoS 1/2 kept in the outbox until acknowledged, `outbox.limit` byte budget; QoS 0 publish fails while disconnected unless enqueued with `store=true`; `session.last_will` fields; `broker.verification.certificate`, `crt_bundle_attach`; `credentials.authentication.certificate/key` for mutual TLS |
| S5 | ESP-IDF ESP-MQTT overview, https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/protocols/mqtt.html | supports MQTT 5.0; TCP, TLS (`mqtts://`), WS/WSS; examples validate with the certificate bundle or a pinned Mosquitto CA |
| S6 | ESP-IDF Mbed TLS page, https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/protocols/mbedtls.html | heap for the `https_request` example with server validation: 42196 B default, 38533 B without keeping the peer certificate, 22013 B with dynamic TX/RX buffers; "subject to change" |
| S7 | ESP-IDF certificate bundle, https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/protocols/esp_crt_bundle.html | bundle from Mozilla NSS, full list 130+ certs or ~38-cert filtered list; cross-signed verify adds ~1 KB peak heap during handshake |
| S8 | esp32-camera README, https://raw.githubusercontent.com/espressif/esp32-camera/master/README.md | JPEG buffer can be sized separately (`jpeg_buffer_size`, example 128 KB); PSRAM needed above CIF; `jpeg_quality` 0-63, lower = better quality |
| S9 | ESP-IDF RAM usage guide, https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/performance/ram-usage.html | only pointers (no numbers) for Wi-Fi/lwIP/Mbed TLS heap reduction |

Not sourced (estimates, label as such in the report): Wi-Fi/lwIP heap 40-60 KB (taken from the Wi-Fi spec's estimate),
MQTT client heap 8-15 KB, VPS monthly price, router price, ring-buffer size. Whether Mbed TLS on ESP32 skips certificate
date checks when the clock is unset was **not** confirmed by any fetched page; treat "TLS needs a correct clock" as the
safe assumption and test it.

Project sources: `mqtt-status.md` (evidence with file:line), `11-wifi-design/spec.md`, `status.schema.json`,
`07-mold-detection/06-integration/INDEX.md`, `10-data-logging/docs/formats.md`, `Ameer_Design_Brief_2026-12-04.md:17-21,89-92`.

## B. Mosquitto on the Nitro (illustrative)

```conf
# /etc/mosquitto/conf.d/fyp.conf   (Mosquitto 2.x)
per_listener_settings false
listener 1883 192.168.50.10        # the Nitro's LAN IP only (DHCP reservation or static). Not 0.0.0.0.
allow_anonymous false
password_file /etc/mosquitto/fyp.passwd   # mosquitto_passwd -c ... ; one user per device
acl_file      /etc/mosquitto/fyp.acl
persistence true                    # keeps retained status across broker restarts
max_queued_messages 100             # small: telemetry is QoS 0 anyway
```

`/etc/mosquitto/fyp.acl` (no user has write access to any `cmd` topic; Mosquitto denies anything not granted):
```
user box1-sensor
topic write fyp/box1/sensor/telemetry
topic write fyp/box1/sensor/status
topic write fyp/box1/sensor/event

user box1-camera
topic write fyp/box1/camera/status

user nitro
topic read  fyp/box1/#
topic write fyp/box1/camera/event
topic write fyp/box1/camera/status
topic write fyp/box1/mold/result
topic write fyp/box1/laptop/status

user viewer
topic read  fyp/box1/+/telemetry
topic read  fyp/box1/+/status
topic read  fyp/box1/+/event
topic read  fyp/box1/mold/result
```
Firewall (ufw, illustrative): `ufw default deny incoming`; `ufw allow from 192.168.50.0/24 to any port 1883 proto tcp`.

Tests for step 1: `mosquitto_pub` without credentials -> refused; as `viewer` publish to telemetry -> dropped (check with
a subscriber that nothing arrives); as `box1-sensor` publish to `fyp/box1/sensor/cmd` -> dropped; from another subnet
-> connection refused.

## C. Optional VPS bridge (out only, illustrative)

```conf
# on the Nitro, appended to fyp.conf
connection vps-mirror
address vps.example.org:8883
bridge_cafile   /etc/mosquitto/bridge/ca.crt
bridge_certfile /etc/mosquitto/bridge/nitro.crt
bridge_keyfile  /etc/mosquitto/bridge/nitro.key
keepalive_interval 60
topic fyp/box1/sensor/status    out 1
topic fyp/box1/sensor/event     out 1
topic fyp/box1/mold/result      out 1
topic fyp/box1/sensor/telemetry60 out 0   # laptop republishes a 60 s downsample here (rate limit for the uplink)
```
Option names `bridge_certfile`, `bridge_keyfile` and `keepalive_interval` were not in the fetched excerpt of S2;
check them against `mosquitto.conf(5)` before use.
On the VPS: `listener 8883`, `cafile`/`certfile`/`keyfile`, `require_certificate true`, `use_identity_as_username true`;
ACL: `nitro` writes `fyp/box1/#`, web viewers read only. Alternative: WireGuard tunnel Nitro -> VPS, VPS broker
listens only on the wg address, port 1883 never public. No `in`/`both` topics: nothing flows back to the LAN.
(telemetry60 adds one row to the topic table: published by the laptop, QoS 0, not retained.)

## D. Example messages

`fyp/box1/sensor/telemetry`: exactly `11-wifi-design/examples/01-normal-auto.json` (compact). The laptop log line adds:
```json
{"rx_time":"2026-12-20T08:00:05.123Z","topic":"fyp/box1/sensor/telemetry","payload":{ ...schema fyp-sensor-status/1... }}
```
`fyp/box1/sensor/status` (retained): `{"state":"online","boot_count":12,"reset_reason":"POWERON","fw":"auto-1.0"}`;
LWT `{"state":"offline"}`.
`fyp/box1/sensor/event`: `{"seq":1234,"uptime_s":6170,"type":"MODE","value":"MANUAL","cmd":"H0"}`.
`fyp/box1/camera/event`: `{"cam":"CAM1","file":"CAM1_20261220_080000.jpg","bytes":16253,"ok":true,"attempt":1}`.

## E. Board-side sketch of the network task (pseudocode, NOT firmware)

```text
network task (core 0), extends the Wi-Fi spec task:
  after Wi-Fi STA_UP and every reconnect:
      mqtt.connect(client_id="box1-sensor", user/pass from NVS,
                   will_topic=".../sensor/status", will_retain=true, will_msg='{"state":"offline"}', keepalive=15)
      on success: publish retained status online; flush RAM ring (backfill, oldest first, max 5 msg/s)
  every new snapshot seq (5 s): copy snapshot under spinlock -> format into static json_buf -> publish telemetry QoS0
  on event from loop() queue: publish event (rate-limited 10/min, coalesce same type)
  on failure: backoff 2,4,8..60 s + jitter; never block loop(); never Serial.print here
  never subscribe to anything
```

## F. Size and timing arithmetic
- Telemetry 5 s x ~0.65 KB = ~11 MB/day on the LAN log (JSONL), ~0.9 MB/day at 60 s for the VPS.
- Serial image transfer: 115200 baud / 10 bits per byte = 11.5 KB/s, so 16 KB takes ~1.4 s and 60 KB ~5.2 s per hop
  (camera->controller and controller->laptop overlap because the controller streams in chunks).
- RAM ring: 60 entries x ~100 B (packed binary, not JSON) = ~6 KB.

## G. Why not ESP-NOW or a sensor-to-camera link
ESP-NOW would need a gateway ESP32 attached to the laptop and gives no standard tooling for logging/remote view; it
solves a range/no-router problem the box does not have. A sensor-board-to-camera-board link is not needed: the laptop
already sees both, and keeping boards independent keeps control free of camera faults.
