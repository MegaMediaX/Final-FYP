# "Check now": who does what

The app asks, the camera laptop answers. The laptop only makes outgoing requests.

| Step | Who | Call (under `/api/v1/`) |
|---|---|---|
| Ask for a check | app (no sign-in, rate limited) | `POST check` `{}` |
| Watch it | app | `GET check` |
| Pick it up, every 2 s | camera laptop | `GET check/next` -> `{"id": n}` or `{"id": null}` |
| Photo taken, model running | camera laptop | `POST check/step` `{"id", "step": "scoring", "source": "esp32|webcam|network|folder|simulated"}` |
| Model's answer | camera laptop | `POST check/result` `{"id", "verdict": "NORMAL|SUSPECT|CANNOT_JUDGE", "photo": base64 JPEG if SUSPECT}` |

The three laptop calls need `Authorization: Bearer <camera key>`. The server then asks for the second opinion
(only for SUSPECT, only for a real photo, at most 20 a day) and e-mails the farmer (only when that says mold).

Outcomes: `healthy`, `mold`, `check` (flagged but not confirmed: a person must look), `cannot_judge`,
`no_camera` (nobody picked it up in 30 s), `timeout`. Photos are never stored or served.

## Run on the laptop
    FYP_CAMERA_KEY=<key> python3 tools/check_agent.py --url https://oradion.tech/chamber --webcam 0
Use the Python that has the demo's libraries (torch). Needs `data/bank.pt` from `build_bank.py`.

The ESP32-CAM firmware has no web address to fetch a photo from (it answers over a serial link), so today
the photo comes from the laptop webcam.

## Make the camera key (once, on the server, in releases/<n>/20-iot/deploy)
    docker compose -f compose.yaml -f compose.traefik.yaml exec app python server/admin.py --data /data add-device nitro camera

## Settings in /etc/fyp-iot/fyp-iot.env (then recreate the container)
- `ANTHROPIC_API_KEY`: switches the second opinion on.
- `FYP_SMTP_HOST`, `FYP_SMTP_PORT`, `FYP_SMTP_USER`, `FYP_SMTP_PASSWORD`, `FYP_SMTP_FROM`, `FYP_ALERT_TO`: switch the e-mail on.

`server/opinion/` is a copy of `15-mold-v3/10-vps-second-opinion/bundle/`; change it there, not here.
