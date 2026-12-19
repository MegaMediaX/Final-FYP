# Deploying 20-iot to a VPS

**The first release is on the server: see "Deployed" at the end.** It is a live server that also holds
eBaladiyati staging, so change nothing on it beyond this app.

## What gets installed

```
browser / board --HTTPS--> the web server on the VPS --http--> 127.0.0.1:8770 --> container "fyp-iot"
                           (new site chamber.oradion.tech)                          volume "fyp-iot_data"
```

The public address is **https://chamber.oradion.tech/** (Marven's choice). No existing site is edited.

- One container, non-root, read-only file system, no Linux capabilities, 256 MB, half a CPU, 100 processes.
- Its own Docker network and volume. No database, network, volume or secret shared with eBaladiyati.
- It serves the farmer app (`/`), the sign-in page (`/login`) and the API (`/api/v1/`).
- **Open mode (Marven's choice for now): no sign-in.** Anyone with the address sees the readings and camera results
  and can change the camera timer. Nothing can be switched on or off from the web.
- The board and the camera laptop still each need their own key, revocable one at a time.
- Demo mode shows simulated data, marked as such, until a real board reports.
- Settings are in `/etc/fyp-iot/fyp-iot.env`: `FYP_AUTH`, `FYP_DEMO`, `FYP_BAYS` (see the example file).

## Redeploying this version (Traefik host)

1. Unpack the new bundle into `/opt/fyp-iot/releases/2/`.
2. Add to `/etc/fyp-iot/fyp-iot.env`: `FYP_AUTH=open`, `FYP_DEMO=1`, `FYP_BAYS=2`.
3. In `releases/2/20-iot/deploy/`, always with **both** compose files (without the second the routing is lost):
   ```bash
   sudo FYP_TAG=2 docker compose -f compose.yaml -f compose.traefik.yaml up -d --build
   ```
4. Create the device keys (each shown once); no user accounts are needed:
   ```bash
   sudo FYP_TAG=2 docker compose -f compose.yaml -f compose.traefik.yaml exec app python server/admin.py add-device board1 board
   ```
   ```bash
   sudo FYP_TAG=2 docker compose -f compose.yaml -f compose.traefik.yaml exec app python server/admin.py add-device camera1 camera
   ```
5. Check: `.../api/v1/health` shows `"auth": "open"`; `.../api/v1/latest` answers 200 with `"demo": true`;
   `PUT .../api/v1/mode` answers 403; the other sites still work.

Rollback: the same `up -d` command in `releases/1/20-iot/deploy/` with `FYP_TAG=1`, after removing the three new
lines from the env file (release 1 asks for a sign-in).

## Before the first deploy (on the laptop)

```bash
python3 -m pytest -q
```

```bash
sh deploy/bundle.sh /tmp/fyp-iot.tar.gz
```

The archive holds the server, the web app and these files. Check the list it prints.

## DNS record

Public DNS for `oradion.tech` is at `dns-parking.com` name servers (Hostinger's), so it is managed in the
Hostinger panel, DNS zone of `oradion.tech`. Add one record and change nothing else:

| Type | Name | Value | TTL |
|---|---|---|---|
| `A` | `chamber` | the VPS IPv4 address (see question 2) | 300 |

Add no `AAAA` record unless the VPS really serves that IPv6 address. There is no `CAA` record today, so
Let's Encrypt may issue. Check before going on:

```bash
dig +short chamber.oradion.tech
```

## Steps on the server (after go-ahead)

1. Unpack into a new folder, for example `/opt/fyp-iot/releases/1/`.
2. Create the env file (it already names `chamber.oradion.tech`):
   ```bash
   sudo install -D -m 600 /opt/fyp-iot/releases/1/20-iot/deploy/fyp-iot.env.example /etc/fyp-iot/fyp-iot.env
   ```
3. Build and start (from `releases/1/20-iot/deploy/`):
   ```bash
   sudo FYP_TAG=1 docker compose up -d --build
   ```
4. Create the accounts (the password is typed, never put on a command line):
   ```bash
   sudo docker compose exec app python server/admin.py add-user marven
   sudo docker compose exec app python server/admin.py add-device board1 board
   sudo docker compose exec app python server/admin.py add-device camera1 camera
   ```
   Each key is shown once.
5. Copy the web server configuration first. Then, once the DNS record answers, get the certificate:
   ```bash
   sudo certbot certonly --nginx -d chamber.oradion.tech
   ```
   certbot asks for a contact address and agreement to Let's Encrypt's terms the first time.
6. Add `nginx-limits.conf.example` as `/etc/nginx/conf.d/fyp-iot-limits.conf` and `nginx-site.conf.example` as a
   new site `chamber.oradion.tech`. Run `sudo nginx -t`, and only then reload.
7. Check that renewal works:
   ```bash
   sudo certbot renew --dry-run
   ```
8. Check: `https://chamber.oradion.tech/api/v1/health` answers; `/` signs in; `/api/v1/latest` without signing in
   answers 401; port 8770 is closed from outside; the other sites still work.

## Point the devices at it

- Board: in `secrets.h` set `SERVER_URL` to `https://chamber.oradion.tech` (no slash at the end), `DEVICE_ID`, `DEVICE_KEY`, `SERVER_CA` (the root certificate of the
  certificate chain, ISRG Root X1 for Let's Encrypt, taken from the issuer's own site) and `SYNC_MS 5000`.
  Keep `REMOTE_COMMANDS 0` until monitoring has been stable.
- Camera laptop, one command per bay that prints `NORMAL`, `SUSPECT` or `CANNOT_JUDGE` (see `tools/camera_agent.py`):
  `FYP_API_TOKEN=<camera key> python3 tools/camera_agent.py --url https://chamber.oradion.tech --detector NAME --check 1="..." --check 2="..."`
- Simulator, to try the server before any hardware:
  `FYP_DEVICE_KEY=<board key> python3 sim/board.py --url https://chamber.oradion.tech --device-id board1`

A lost or leaked key: `admin.py revoke-device ID`, then `add-device` with a new id.

## Update, rollback, removal

- Update and rollback: as under "Redeploying", with the new or previous release number. The data volume stays.
- Back up (stop first so the databases are consistent):
  ```bash
  sudo docker compose stop && sudo docker run --rm -v fyp-iot_data:/data:ro -v "$PWD":/backup python:3.12-slim tar -czf /backup/fyp-iot-data.tar.gz -C /data . && sudo docker compose start
  ```
  The backup holds the board key: keep it private.
- Remove completely: remove the new site and limits files, reload, delete the `chamber` DNS record, `sudo docker compose down`, and, only if the data
  is no longer wanted, `sudo docker volume rm fyp-iot_data`.

The board keeps controlling the chamber by itself whenever the server or the internet is down.

## Tried locally

The container, sign-in and the simulator, and real nginx in front of the server on 127.0.0.1. No HTTPS, no
certificate, no DNS change and nothing on the VPS.

The server can also run as a folder of a site (`FYP_PREFIX=/name`, tested). It is not used here: other pages
of the same host could then read a signed-in farmer's session.

## What open mode means

- Anyone who finds the address can read everything shown, and can change or switch off the camera timer. Rate limits
  slow abuse but cannot stop it. Check the timer before relying on it.
- No one can operate the fans, humidifier, cooler or pump from the web. The board's own control is unaffected.
- With accounts instead (remove `FYP_AUTH=open`), people sign in and remote control becomes possible.
- The board key is stored readable in the data volume (the server needs it to check signatures).
- One server serves one chamber and one active board.

Untested without hardware: any real camera, the capture commands, and a real board.

## Deployed 2026-12-19 (waiting for DNS)

Running on 72.62.182.195 (the n8n server, which also holds eBaladiyati staging) as container `fyp-iot-app-1`,
release `/opt/fyp-iot/releases/1/`, routed by Traefik with `deploy/compose.traefik.yaml` (not the nginx steps above).
It joins Traefik's `n8n_default` network. Not yet public: the `A` record `chamber` is missing and there is no
certificate or account. After the record exists: `docker restart fyp-iot-app-1` to make Traefik request the certificate.
Remove: in `releases/1/20-iot/deploy`, `docker compose -f compose.yaml -f compose.traefik.yaml down`.

## Public at https://oradion.tech/chamber (2026-12-19)

Release 2, open mode, demo data. Traefik path route (`compose.traefik.yaml`), env has `FYP_PREFIX=/chamber` and
`FYP_ALLOW_HOSTS=oradion.tech,www.oradion.tech`. No DNS change; `chamber.oradion.tech` is not used.
Undo: restore `/etc/fyp-iot/fyp-iot.env.before-path` and the earlier routing file, or `docker compose ... down`.
Camera laptop and board must use the base address `https://oradion.tech/chamber`.

2026-12-19: release 3 live (adds ai.html and its link; FYP_TAG=3). Rollback: same command in releases/2 with FYP_TAG=2.
