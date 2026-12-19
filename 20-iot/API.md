# FYP growing box: local HTTP API (`fyp-iot-api/1`)

The contract between the front end (`21-farmer-ui/`), this server and the board.
Base URL: `http://127.0.0.1:8770/api/v1`. All bodies are JSON (UTF-8). All times are UTC, `YYYY-MM-DDTHH:MM:SSZ`,
taken from the laptop clock (the board has no clock).

> This departs from `13-iot-architecture`, which recommended **no remote commands**. Commands exist here because the
> task asked for them. They are limited as described in "Safety rules", and the board can refuse all of them
> (`REMOTE_COMMANDS 0` in the sketch). Tested only against a simulator, never on the real box.

## 1. Basics

**Authentication.** Every route except `GET /health` needs `Authorization: Bearer <token>`. The token is printed
nowhere; read it from `20-iot/data/secrets.json` (`user_token`), created on first server start. The front end
should ask the user to paste it and keep it in `sessionStorage`; never write it into source files.

**Same origin.** Start the server with `--static ../21-farmer-ui` and the UI is served at `/` with no CORS. To
serve the UI from another port, start the server with `--cors-origin http://127.0.0.1:5173` (exact origin).

**Writing.** `POST` / `PUT` need `Content-Type: application/json`, body up to 16 KB. Unknown fields are rejected.

**Errors** (any non-2xx):
```json
{"error": {"code": "validation", "message": "seconds must be an integer from 1 to 30", "field": "seconds"}}
```
| HTTP | `code` | meaning |
|---|---|---|
| 400 | `bad_json`, `validation` | malformed or out of range; nothing was changed |
| 401 | `unauthorized` | missing or wrong token |
| 403 | `forbidden_host` | `Host` header not allowed (see INDEX.md, farm Wi-Fi) |
| 404 | `not_found` | |
| 405 | `method_not_allowed` | |
| 409 | `board_offline`, `not_manual`, `remote_disabled` | the board cannot take this command now |
| 413 / 415 | `too_large`, `unsupported_media_type` | |
| 429 | `rate_limited` | too many wrong tokens or commands; wait and retry |

**Polling.** Poll `GET /latest` every 2 to 5 s. There is no push channel.

## 2. Read routes

### `GET /health` (no token)
```json
{"ok": true, "api": "fyp-iot-api/1", "server_time": "2026-12-19T10:00:05Z"}
```

### `GET /latest`
Everything for the main screen. Before the first board message, `status`, `actuators`, `mode` are `null`.
```json
{
  "server_time": "2026-12-19T10:00:05Z",
  "board": {"online": true, "last_seen": "2026-12-19T10:00:04Z", "age_s": 1.2, "simulated": true},
  "status": {
    "schema": "fyp-sensor-status/1",
    "source": "mock-synthetic",
    "device": {"uptime_s": 725, "boot_count": 1, "reset_reason": "POWERON", "heap_free": null, "fw": "fyp-iot-sim"},
    "net": {"mode": "STA", "rssi_dbm": -55},
    "sample": {"seq": 145, "age_s": 1.6, "stale": false, "time": null},
    "sensors": {"t1": 22.31, "t2": 22.44, "tavg": 22.38, "airT": 22.6, "rh": 87.4,
                "soil1": 66, "soil2": 68, "soil": 67, "co2": 912, "co2warm": false},
    "sensor_err": [],
    "control": {"mode": "AUTO", "fan": false, "hum": false, "cool": false, "pump": false, "pump_blocked": false,
                "fanWhy": "-", "temp_ctrl": 22.6, "temp_src": "airT"},
    "alerts": []
  },
  "actuators": {"fan": false, "hum": false, "cool": false, "pump": false},
  "mode": {"value": "AUTO", "manual_left_s": 0, "remote_commands_enabled": true},
  "setpoints_in_sync": true,
  "alarms": [],
  "mold": null
}
```
- `status` is the `11-wifi-design/status.schema.json` payload (the server adds the message age to `sample.age_s`).
  A sensor value of `null` means ERR: show "no reading", never 0.
- When `board.online` is `false`, the values are the **last known** ones; show them as old.
- `board.simulated` is `true` for the simulator. **Show a visible "SIMULATED" badge.**

### `GET /history?from=&to=&limit=&step=`
All optional. `from`/`to`: UTC times as above (default: last 24 h). `step`: seconds per bucket, 0 = raw (default 0);
numbers are averaged per bucket, on/off and mode take the last value. `limit`: 1 to 5000 (default 1000); when
there are more points, the **newest** are kept and `truncated` is `true`. Oldest first. One raw point per 5 s.
For a chart of a day use `step=120`.
```json
{"from": "2026-12-18T10:00:05Z", "to": "2026-12-19T10:00:05Z", "step": 60, "truncated": false,
 "points": [{"t": "2026-12-19T09:59:00Z", "airT": 22.6, "rh": 87.4, "co2": 912, "soil": 67, "soil1": 66,
             "soil2": 68, "t1": 22.31, "t2": 22.44, "tavg": 22.38,
             "fan": false, "hum": false, "cool": false, "pump": false, "mode": "AUTO"}]}
```

### `GET /actuators`
```json
{"online": true, "actuators": {"fan": true, "hum": false, "cool": false, "pump": false},
 "mode": {"value": "MANUAL", "manual_left_s": 241, "remote_commands_enabled": true},
 "pending": [{"id": 1797000123, "actuator": "pump", "action": "pulse", "seconds": 5, "state": "queued",
              "result": null, "created_at": "2026-12-19T10:00:06Z", "expires_at": "2026-12-19T10:00:36Z"}]}
```
`actuators` and `mode` are `null` before the first board message. **Only `actuators` shows what the relays are
doing.** A queued command is not a change.

### `GET /alarms?active=1&limit=100`
`active=1` (default) lists current alarms; `active=0` lists history, newest first.
```json
{"alarms": [{"code": "BOARD_OFFLINE", "level": "alarm", "message": "No message from the board for 30 s or more.",
             "raised_at": "2026-12-19T10:01:00Z", "cleared_at": null}]}
```
| code | level |
|---|---|
| `BOARD_OFFLINE`, `STALE`, `MANUAL_MODE`, `PUMP_BLOCKED` | alarm |
| `SENSOR_ERR`, `T_HIGH`, `T_LOW`, `CO2_HIGH`, `MOLD_SUSPECT` | warn |
| `REBOOTED` | warn (alarm after brown-out or crash) |
| `RH_HIGH`, `RH_LOW`, `CO2_WARMUP` | info |

## 3. Control routes

### `PUT /mode`
```json
{"mode": "MANUAL", "duration_s": 300}
```
`mode`: `AUTO` or `MANUAL`. `duration_s` (MANUAL only): 30 to 900, default 300. The board goes back to AUTO by
itself when the time runs out, even with no network. Send `MANUAL` again to restart the timer.
Answer `202`: `{"command": {...}}` with `actuator: "mode"`, `action: "manual"` or `"auto"`, plus `duration_s` for manual.

### `POST /commands`
Only in MANUAL (or with a MANUAL request still on its way), else `409 not_manual`.
| `actuator` | `action` | `seconds` |
|---|---|---|
| `fan`, `hum`, `cool` | `on`, `off` | not allowed |
| `pump` | `pulse` | required, integer 1 to 30 |
| `pump` | `off` | not allowed |
```json
{"actuator": "pump", "action": "pulse", "seconds": 5}
```
Answer `202`:
```json
{"command": {"id": 1797000123, "actuator": "pump", "action": "pulse", "seconds": 5, "state": "queued",
             "result": null, "created_at": "2026-12-19T10:00:06Z", "expires_at": "2026-12-19T10:00:36Z"}}
```

### `GET /commands/{id}` and `GET /commands?limit=20`
`{"command": {...}}` or `{"commands": [...]}` (newest first).

| `state` | meaning (final states are bold) |
|---|---|
| `queued` | waiting for the board's next message (normally under 2 s) |
| `sent` | sent to the board, no answer yet |
| **`applied`** | the board did it (`result`: `ok`) |
| **`refused`** | the board said no; `result` says why (table below) |
| **`expired`** | the board never received it |
| **`unconfirmed`** | sent, but no answer (link lost or board restarted). It **may** have run; check `actuators` |

| `result` when refused | meaning |
|---|---|
| `not_manual` | manual time ran out before the command arrived |
| `no_sensor` | the reading this actuator depends on is missing |
| `bad_command` | the board did not accept the command as written |
| `too_cold` | cooler ON refused below 18 °C |
| `too_wet` | humidifier ON refused at 98 % RH or more; pump refused at 95 % soil moisture or more |
| `min_off_time` | cooler must stay off 3 min (fans/humidifier 5 s) before switching on again |
| `pump_gap` | wait 60 s after a pump pulse |
| `pump_budget` | manual pump time is limited to 60 s per hour |
| `pump_busy` | a pulse is already running |
| `disabled` | remote commands are off on the board |

### `GET /setpoints`
```json
{"desired": {"co2_fan_on": 1000, "co2_fan_off": 800, "rh_fan_on": 95, "rh_fan_off": 90, "rh_hum_on": 85,
             "rh_hum_off": 90, "t_cool_on": 24, "t_cool_off": 21, "soil_pump_on": 60},
 "reported": {"co2_fan_on": 1000, "co2_fan_off": 800, "rh_fan_on": 95, "rh_fan_off": 90, "rh_hum_on": 85,
              "rh_hum_off": 90, "t_cool_on": 24, "t_cool_off": 21, "soil_pump_on": 60},
 "in_sync": true,
 "limits": {"co2_fan_on": [600, 2000], "co2_fan_off": [400, 1800], "rh_fan_on": [90, 99], "rh_fan_off": [85, 97],
            "rh_hum_on": [70, 92], "rh_hum_off": [75, 95], "t_cool_on": [20, 25], "t_cool_off": [18, 23],
            "soil_pump_on": [30, 80]}}
```
`reported` is what the board says it uses (`null` before the first message). Use `limits` to build the form.

### `PUT /setpoints`
Send any subset; integers only; answer `200` with the same body as `GET /setpoints`.
```json
{"t_cool_on": 23, "t_cool_off": 20}
```
The merged result must satisfy every limit and: `co2_fan_on - co2_fan_off >= 100`, `rh_fan_on - rh_fan_off >= 2`,
`rh_hum_off - rh_hum_on >= 2`, `t_cool_on - t_cool_off >= 2`. Otherwise `400`, nothing changes. Saved while the
board is offline and applied when it returns (`in_sync` turns `true`).

## 4. Mold check

Advisory only. It never drives a relay. The detector is **not validated**; the UI must show that.

### `GET /mold` and `GET /mold/history?limit=20`
```json
{"result": {"id": 3, "checked_at": "2026-12-19T09:30:00Z", "verdict": "SUSPECT", "score": 0.71, "threshold": 0.55,
            "detector": "demo-anomaly", "camera": "CAM1", "note": "change in lower left",
            "simulated": true, "validated": false}}
```
`result` is `null` when nothing was checked yet. History: `{"results": [...]}`, newest first.
`verdict`: `NORMAL`, `SUSPECT`, or `CANNOT_JUDGE`. `score`, `threshold`, `camera`, `note` may be `null`.
Suggested words: NORMAL = "no change flagged (this does not prove the crop is healthy)"; SUSPECT = "please look at
the crop"; CANNOT_JUDGE = "photo not usable".

### `POST /mold`
Used by the laptop detector (`tools/post_mold.py`), not by the farmer UI.
```json
{"verdict": "NORMAL", "detector": "demo-anomaly", "score": 0.21, "threshold": 0.55, "camera": "CAM1",
 "note": null, "simulated": false}
```
Only `verdict` and `detector` are required. Answer `201` `{"result": {...}}`.

## 5. Board route: `POST /device/sync` (not for the UI)

The board calls the server every 2 s. It opens no port of its own. Both directions are signed with the device key
(`device_key` in `secrets.json`), which is never sent over the network.

Headers: `X-FYP-Boot` (8 hex digits, random per boot), `X-FYP-Counter` (rises with each call),
`X-FYP-Signature` = hex `HMAC-SHA256(key, "req\n" + boot + "\n" + counter + "\n" + body)`.
The server rejects a wrong signature or a counter it has already seen (`401`).

Body (`status` is the full payload shown above):
```json
{"proto": "fyp-iot/1", "status": {"schema": "fyp-sensor-status/1"},
 "setpoints": {"co2_fan_on": 1000}, "manual_left_s": 0, "remote": true,
 "acks": [{"id": 1797000123, "result": "ok"}]}
```
Answer: `text/plain`, header `X-FYP-Signature` over `"rsp\n" + boot + "\n" + counter + "\n" + answer`:
```
v=1
sp=co2_fan_on:1000,co2_fan_off:800,rh_fan_on:95,rh_fan_off:90,rh_hum_on:85,rh_hum_off:90,t_cool_on:23,t_cool_off:20,soil_pump_on:60
cmd=1797000123,pump,pulse,5
```
`sp` appears only when the board's set points differ. `cmd` lines are `id,target,action,number`
(`target`: `mode`, `fan`, `hum`, `cool`, `pump`). The board ignores an id it has already handled.

## 6. Safety rules

1. The control rules run on the board. Losing Wi-Fi or the server changes nothing in AUTO.
2. MANUAL set from the app always ends: after `duration_s` (900 max), after 60 s without the server, or at a reboot.
3. Switching **off** is never refused while in MANUAL. Switching on is limited by the table in section 3, checked **on the board**.
4. In MANUAL the board still forces the cooler off without a temperature or below 18 °C, and the humidifier off
   without a humidity reading or at 98 % RH or more.
5. Ranges are checked twice: by the server and again by the board.
6. Traffic is **not encrypted**. Anyone on the same network can read the readings and could capture the user token.
   Keep the server on 127.0.0.1, or on a private WPA2 network only. Never forward the port to the Internet.

## Hosted mode (server started with `--accounts`, see DEPLOY.md)

With `--prefix /finalyearproj` (or `FYP_PREFIX`) every address above starts with that path, and nothing is
answered outside it. Clients use the base URL `https://host/finalyearproj`; a browser app should use
relative addresses (`api/v1/…`).

Everything above applies, with these differences. HTTPS comes from the reverse proxy.

| Route | Body | Answer |
|---|---|---|
| `POST /login` (no token) | `{"user":"…","password":"…"}` | `200 {"token":"…"}`; `401` wrong; `429` after 5 failures in 5 minutes |
| `POST /logout` | `{}` | `200 {"ok":true}` |

- The session token is sent as `Authorization: Bearer …` and lasts 12 hours. The laptop's shared token does not work.
- `GET /login` (no `/api/v1`) redirects to `login/`, a sign-in page that stores the token in
  `sessionStorage['fyp-token']` and opens the app.
  An app can also show its own form and call `POST /login`. On `401`, send the person to `/login`.
- The board sends `X-FYP-Device: <id>` and signs with that device's key. The laptop simulator and sketch
  always send it; the local server ignores it.
- A camera key works only for `POST /mold`.

Front end files are sent gzipped when the browser accepts it, with `ETag` and `Cache-Control: no-cache`
(an unchanged file answers `304`). API answers are never cached.

In both modes, switching off (`action: "off"`) and returning to AUTO are not held back by the rate limit
or the queue of waiting commands. They still need a board that is online.

## Open mode (`FYP_AUTH=open` or `--open`): no sign-in

- Every `GET` under `/api/v1/` works without a token. `GET /health` has `"auth": "open"` (else `"accounts"` or `"token"`).
- `PUT /mode`, `PUT /setpoints`, `POST /commands` answer `403` with code `read_only`. `/login` and `/logout` are `404`.
  The board is never sent commands or set points. `latest.mode.remote_commands_enabled` is `false`.
- `GET /latest` also has `"read_only": true|false` and `"demo": true|false` (these two exist in every mode).
- `POST /device/sync` and `POST /mold` still need the device's key.
- The only change anyone can make is the camera timer below.

## Camera schedule (all modes)

`GET /mold-schedule` (no token in open mode; a camera key may also read it):

```json
{
  "server_time": "2026-12-19T12:00:00Z",
  "enabled": true,
  "interval_hours": 12,
  "selected_bays": [1],
  "bay_count": 2,
  "limits": {"interval_hours": [1, 168]},
  "bays": [
    {"bay": 1, "selected": true, "last_check": "2026-12-19T09:00:00Z", "next_check": "2026-12-19T21:00:00Z",
     "last_result": {"id": 7, "checked_at": "2026-12-19T09:00:00Z", "verdict": "NORMAL", "detector": "my-detector",
                     "score": 0.21, "threshold": 0.55, "camera": "bay1", "note": null, "bay": 1,
                     "simulated": false, "validated": false}},
    {"bay": 2, "selected": false, "last_check": null, "next_check": null, "last_result": null}
  ]
}
```

- `PUT /mold-schedule` takes exactly `{"enabled": true, "interval_hours": 12, "selected_bays": [1]}` and answers `200`
  with the object above. `interval_hours`: integer 1 to 168. `selected_bays`: different numbers from 1 to `bay_count`,
  at least one when enabled. Otherwise `400`. More than 10 changes a minute from one address, or 30 in total: `429`.
- `next_check` is `null` unless the timer is on and the bay selected. A time at or before `server_time` means "due".
- `bay_count` comes from `FYP_BAYS` / `--bays` (default 2, at most 16), one per camera.
- `POST /mold` takes an extra optional `"bay"`. `MOLD_SUSPECT` stays raised while any bay's latest result is `SUSPECT`.

## Demo mode (`FYP_DEMO=1` or `--demo`)

Until a real board has ever synced, reads show made-up readings (24 h of history) and camera results, kept in memory
only. They are flagged: `latest.demo` `true`, `board.simulated` `true`, `mold.simulated` `true`, `detector` `"demo"`.
A `last_result` with detector `demo` means no camera has checked that bay. After the first real sync the demo data is
never shown again, and an absent board shows as offline.
