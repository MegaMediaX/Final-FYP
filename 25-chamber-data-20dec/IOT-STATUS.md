# IoT status, 20 Dec 14:20 UTC (demo 22 Dec)

**Server is updated and live (release 8). The board does not upload yet: `secrets.h` is missing.**

| Part | State |
|---|---|
| Live server oradion.tech/chamber | Release 8, healthy. Accepts the final camera board format |
| Simulated data | Souk El Gharb December shape (made up, labelled simulated); ends at the first real upload |
| Device on the server | `board2` active, `board1` revoked |
| `secrets.h` | Missing |
| Board code -> local server test | Passes, signature included; 184 server tests pass |
| Manual mode, no remote control | Unchanged |

## Left to do
1. You: `python3 iot/make_secrets.py`, device id **board2** (`iot/SECRETS.md`). If the key is lost,
   revoke board2 and add board3 (`iot/SERVER-UPDATE.md` step 4).
2. Board session: upload the camera board, check `NET?` shows `wifi=OK last_http=200`.
3. On the site: readings appear, no "simulated" badge.

## Server backups (root only, /root on the VPS)
`fyp-data-demo.tar.gz` brings the simulated data back (release 7/8 rollback section of SERVER-UPDATE.md).
`fyp-data-before-7.tar.gz`, `fyp-data-before-8.tar.gz`. Back to the previous code: `FYP_TAG=7`, `up -d` in releases/7.

## Still untested (needs the hardware)
HTTPS and certificate on the ESP32, memory during a photo with Wi-Fi on, the link wire itself.
The sensor board went silent several times on 20 Dec; the app then shows a STALE alarm.
Camera check results are not sent by the board.

## Green/red camera cards (release 9, live since 20 Dec 19:27)
Page: https://oradion.tech/chamber/ , panel "Camera check". Green "Looks normal", red "Looks different",
grey "Check not running" (no new photo scored for about 3 minutes). Only verdict and time are sent.

On the laptop, four terminals, from `FYP-ready-tomorrow/demo` (photos need the USB camera, see SAY-THIS.md):

    PHOTO_WAIT=50 ./demo.sh chamber-photos /dev/ttyUSB?
    ./demo.sh chamber-run CAM1
    ./demo.sh chamber-run CAM2
    python3 /home/marven/Documents/Final-FYP/20-iot/tools/send_mold.py

`replay` and webcam runs are not sent. Without internet the local pages keep working; nothing is queued.
If the check is stopped right after a red result, the site's "camera saw a change" warning stays until a normal
result arrives. Key: `~/.config/fyp-demo/camera_key` (0600, do not share). Backup: `/root/fyp-data-before-9.tar.gz`.

Undo (on the server):

    cd /opt/fyp-iot/releases/8/20-iot/deploy && FYP_TAG=8 docker compose -f compose.yaml -f compose.traefik.yaml up -d
