# Update the live Chamber app server (owner runs this, about 15 minutes)

Why: the live server refuses the camera board's upload (HTTP 400, "unknown field: heat").
Bundle: `fyp-iot-release.tar.gz` in this folder (your current local web app and server, plus Ameer's
heat / water changes in 6 files). No keys or passwords inside.

Nothing on the server was looked at directly or changed. It also hosts other things: touch only fyp-iot.

## 1. Copy the bundle (on the laptop, in this folder)

```bash
scp fyp-iot-release.tar.gz YOUR_LOGIN@72.62.182.195:/tmp/
```

## 2. On the server: find the live release

    ssh YOUR_LOGIN@72.62.182.195
    sudo docker ps --filter name=fyp-iot --format '{{.Image}}'     # prints fyp-iot:N
    ls /opt/fyp-iot/releases/

Set the two numbers (OLD = N above, NEW = the next unused number) and keep this shell open:

    OLD=3; NEW=4        # change to what you saw
    cd /opt/fyp-iot/releases
    sha256sum /tmp/fyp-iot-release.tar.gz      # compare with the value from when the bundle was built
    sudo mkdir $NEW && sudo tar -xzf /tmp/fyp-iot-release.tar.gz -C $NEW
    sudo diff -rq $OLD $NEW

Expected differences: `server.py`, `store.py`, `validate.py`, `art.js`, `i18n.js`, `views.js` and `demo.py` (new simulated data)
(and caches). **Stop if anything else differs**, above all web files or the compose files: the live
release is then not what this bundle was built from.

## 3. Back up, then update

    cd /opt/fyp-iot/releases/$OLD/20-iot/deploy
    C="docker compose -f compose.yaml -f compose.traefik.yaml"
    sudo cp /etc/fyp-iot/fyp-iot.env /etc/fyp-iot/fyp-iot.env.before-$NEW
    sudo FYP_TAG=$OLD $C stop
    sudo docker run --rm -v fyp-iot_data:/data:ro -v /root:/backup python:3.12-slim tar -czf /backup/fyp-data-before-$NEW.tar.gz -C /data .
    sudo FYP_TAG=$OLD $C start

    cd /opt/fyp-iot/releases/$NEW/20-iot/deploy
    sudo FYP_TAG=$NEW $C up -d --build

## 4. Device key

    sudo FYP_TAG=$NEW $C exec app python server/admin.py list
    sudo FYP_TAG=$NEW $C exec app python server/admin.py add-device board1 board

The key is shown **once**. Type or paste it only into `make_secrets.py` (see SECRETS.md).
If it says board1 was used, or a board is already active:
`... admin.py revoke-device board1` then `... admin.py add-device board2 board` (give `board2` to the script).

## 5. Demo-ready backup (before the board connects)

The first real upload ends the simulated demo data **for good**. This backup lets you get it back.

    sudo FYP_TAG=$NEW $C stop
    sudo docker run --rm -v fyp-iot_data:/data:ro -v /root:/backup python:3.12-slim tar -czf /backup/fyp-data-demo.tar.gz -C /data .
    sudo FYP_TAG=$NEW $C start

## 6. Check

- https://oradion.tech/chamber/api/v1/health answers, with `"auth": "open"`.
- https://oradion.tech/chamber/api/v1/latest shows `"demo": true` (until the board uploads).
- https://oradion.tech/chamber/ and `/chamber/present.html` open; the other sites on the server still work.

## Rollback

Old version again (same shell; data is kept):

    cd /opt/fyp-iot/releases/$OLD/20-iot/deploy
    sudo FYP_TAG=$OLD $C up -d

The old version refuses the board, so after real uploads it shows the board as offline. To get the
simulated demo data back (on old or new version; set T to the one running), restore the step 5 backup.
This replaces the server's fyp-iot database, losing uploads made since:

    T=$NEW
    cd /opt/fyp-iot/releases/$T/20-iot/deploy
    sudo FYP_TAG=$T $C stop
    sudo docker run --rm -v fyp-iot_data:/data -v /root:/backup python:3.12-slim sh -c 'rm -f /data/*.sqlite3* && tar -xzf /backup/fyp-data-demo.tar.gz -C /data'
    sudo FYP_TAG=$T $C start

Unplug the camera board (or its Wi-Fi) first, or it ends the demo data again within seconds.
The backups hold the board key: keep them on the server, root only (`sudo chmod 600 /root/fyp-data-*`).
