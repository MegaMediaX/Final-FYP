# 20-iot — local IoT link for the mushroom chamber

A server, a simulated board, and a new ESP32 client sketch. It runs on the laptop, and is prepared (not
deployed) for a VPS: see [DEPLOY.md](DEPLOY.md). The contract with the farmer app is [API.md](API.md).

**Status (19 Dec 2026): tested in simulation only.** Nothing was flashed, no serial port was opened and
the sketch has **not been run** on an ESP32. A copy of it **compiles** (with the example `secrets.h`,
`nodemcu-32s`, toolchains in `../18-firmware-sim/`): core 2.0.17 uses 70% of flash and 16% of RAM, core 4.0.0
85% and 17%. Signing uses the PSA HMAC call on 4.x and `mbedtls_md_hmac` on 2.x; the 4.x signature has not
been checked against the server by running it.

| Path | What it is |
|---|---|
| `API.md` | API contract `fyp-iot-api/1`, safety rules, example JSON |
| `server/` | HTTP server + SQLite history (Python standard library only) |
| `sim/board.py` | Simulated board and toy chamber. Runs the same control code as the sketch |
| `sim/sim_core.cpp` | C wrapper so Python can call `fyp_core.h` (needs `g++`) |
| `sketch/fyp_iot_client/` | New sketch, `fyp_core.h` (control rules), `secrets.h.example` |
| `server/accounts.py`, `server/admin.py`, `server/login/` | Hosted mode: people, device keys, sign-in page |
| `deploy/` | Container, compose file, proxy example, bundle script |
| `tools/post_mold.py` | Send a mold-check result to the server |
| `tests/` | pytest suite; `tests/stubs/` are stand-in headers for the sketch syntax check |
| `data/` | Created on first start: `secrets.json` and the database. Git-ignored |

## Run it

From `Final-FYP/20-iot/`. Needs Python 3 and `g++`.

```bash
python3 server/server.py --static ../21-farmer-ui/web
```

In a second terminal:

```bash
python3 sim/board.py
```

Open <http://127.0.0.1:8770/>. The app asks for the token: it is `user_token` in `data/secrets.json`,
created on the first start. Leave out `--static` to run the API without the app. Ctrl+C stops each one.

Useful options: `sim/board.py --fault dht` (also `ds`, `co2`, `soil`), `--no-remote`, `--warmup 0`.

Send a mold result (needs the server running):

```bash
FYP_API_TOKEN="$(python3 -c "import json;print(json.load(open('data/secrets.json'))['user_token'])")" python3 tools/post_mold.py SUSPECT --detector demo --simulated
```

## Test

Needs `pytest` and `jsonschema`.

```bash
python3 -m pytest -q
```

172 tests passed on 19 Dec 2026. They cover the control and safety rules, input checks, login,
replay, the network dropping, hosted sign-in and device keys, and server + simulator as two real processes.
The container was also built and run once on this laptop (loopback only, then removed).
Line coverage was **not measured** (`coverage` is not installed).

## Using a phone or a real board on the farm Wi-Fi

By default the server listens on 127.0.0.1 only. To allow the LAN, give the laptop's own address:

```bash
python3 server/server.py --host 192.168.1.50 --allow-host 192.168.1.50 --static ../21-farmer-ui/web
```

No firewall setting was changed; the laptop may need port 8770 allowed, which is your decision.
The link is plain HTTP: anyone on that Wi-Fi can read the app token and then send commands (within
the safety limits). Use it only on a private, password-protected network, never through a router
port-forward.

## The sketch

- It would **replace** `automatic_control_code.ino` on the sensor board. Keep the original as the fallback.
- Core 1 runs sensors, rules and relays; core 0 does Wi-Fi, so a slow network does not block control.
- Remote control is off by default (`REMOTE_COMMANDS 0`). Monitoring works either way.
- The loop watchdog restarts a hung board, and a separate timer switches the pump off. Neither is tested.
- Before first use on hardware: test with the relay loads unplugged, including a
  deliberate hang (`while (1) {}`) during a pump pulse, and check the relay inputs stay off at reset.

## Open mode, camera timer, demo (added 19 Dec)

`python3 server/server.py --open --demo --static ../21-farmer-ui/web`: no sign-in, view and camera timer only, with
simulated data until a board reports. `tools/camera_agent.py` follows the timer and posts a result per bay.
**No camera was used.** The agent was tested with stand-in commands only, and there is no adapter yet from the mold
detector in `../15-mold-v3/` to the one-word output it expects. Details: [API.md](API.md), last three sections.

## Simulation only — not proven

- HTTPS from the ESP32 (certificate, memory, kept-open connection).
- The hosting target is `chamber.oradion.tech`. Its nginx example has not had a certificate or HTTPS run;
  sign-in was tested by request, not by typing into the page.
- The simulator reads all sensors every step; the board reads them every 5 s and soil every 60 s
  (and once more before a manual pulse).

- Sensor reading code, relay wiring and polarity, Wi-Fi reconnect, HTTP and HMAC on the ESP32, NVS
  storage, dual-core timing and memory use. The host syntax check uses approximate headers.
- The simulated chamber is a toy model. Its numbers say nothing about the real chamber.
- The server stores whatever mold result it is given. It detects nothing, and every result is marked
  `validated: false`.

## Where this differs from earlier documents

| Earlier | Here | Why |
|---|---|---|
| `13-iot-architecture`: MQTT | HTTP, board calls the server every 2 s | No broker to install; the board opens no port |
| `13-iot-architecture`: no remote commands | Commands with login, limits and time-out; off by default in the sketch | This task asked for manual control |
| `11-wifi-design`: read-only page on the board | Same status JSON, sent to the laptop | One format for app and history |

The thesis says Wi-Fi is not implemented. That stays true until the sketch runs on the board.
