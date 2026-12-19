# 21-farmer-ui: the farmer's phone screen

A phone-first web page for the mushroom chamber, in English and Arabic (right to left).
Plain HTML, CSS and JavaScript: no build step, no libraries, nothing loaded from the internet.
It talks to the server in `../20-iot` using the contract in `../20-iot/API.md`.

## Run it

No sign-in (what Marven asked for on 2026-12-19), with made-up demo data. From `Final-FYP/20-iot`:

```bash
python3 server/server.py --static ../21-farmer-ui/web --open --demo
```

Open `http://127.0.0.1:8770/?lang=en` or `?lang=ar`. The page shows the information at once.

Without `--open` the server asks for a sign-in (`--accounts`: user name and password; neither flag:
the access code, `user_token` in `20-iot/data/secrets.json`), and the page shows the matching form.
It learns which from `GET /api/v1/health`.

Tests of the display rules (needs Node):

```bash
node --test tests/rules.test.mjs
```

## Online hosting

The plan is `oradion.tech/finalyearproj`, over HTTPS. The page uses relative addresses, holds no
secret in its files and stops polling while in the background. Deployment steps are in
`../20-iot/DEPLOY.md`. Nothing has been deployed by this work.

**In open mode anyone who has the address can see the readings and change the mold-check timer.**
They cannot operate the equipment: the server refuses it.

## What is on the screen

| Tab | Content |
|---|---|
| Now | One overall state, alarms first, temperature, humidity, CO2, casing moisture, what each device is doing, the last and next camera check per bay, then history (6 h, 24 h, 7 days) |
| Settings | Mold check on or off, how often (6, 12, 24, 48 h or 1 to 168 h), which bays. Saving asks "are you sure" |
| Controls | Only when signed in (not in open mode): automatic / manual, equipment buttons, targets |

The number of bays comes from the server (`--bays`, default 2). A camera result is worded "No change
noticed", "Something changed, please look" or "The photo could not be used", never as a diagnosis.

Rules the page follows:

- Old or missing readings are never shown as good. After 15 seconds, or when the box or server is
  silent, a red banner appears, the overall state is "Unknown" and the controls are disabled.
- A command is shown as done only when the box confirms it. Refusals are shown with the reason.
- Simulated data carries a striped "SIMULATED" banner; a demo camera result says no camera checked.
- The timer only records what is wanted. A check happens when a camera program reads it and posts a
  result; a check more than 15 minutes late says so. The page dates this from the last check, because
  the server's `next_check` never lies in the past. A bay never checked shows "Waiting for the first check".

Colour ranges (from the targets in `00-inbox-raw/software.md`; the warning and bad limits are a
display choice, so check them with a grower):

| | Good | Bad |
|---|---|---|
| Temperature | 18 to 25 °C | under 16 or over 28 |
| Humidity | 85 to 95 % | under 75 |
| CO2 | up to 1000 ppm | over 1500 |
| Substrate moisture | 60 % or more | under 40 |

## Checked (2026-12-19)

In the desktop app's browser against the real server code with **demo** data:

- Open mode, English and Arabic: no sign-in, no Controls tab, main page and Settings, save with
  confirmation (the server then returned the new values), a custom value out of range rejected.
- 320 px wide: no sideways scrolling. Server stopped: "no connection", values struck through,
  Settings disabled.
- Access-code mode: sign-in form, then the Controls tab is there.
- 8 rule tests pass.
- A code review found four problems with check times and offline display (a stopped camera was never
  reported; offline, bay results looked current and could falsely say "Check the camera"). Fixed; the
  missed-check and offline cases were then reproduced in the browser. Most screenshots predate this.

Screenshots are in `screenshots/`. `screenshots/before-no-login/` shows the earlier design (sign-in
screen, four tabs); it was tested then against the simulated board, and the manual controls have
not been re-exercised since.

## Not tested

- The real ESP32 box, sensors, relays and pump. Everything above used the simulator.
- The real camera detector and a camera program following the timer.
- Real phones (Android, iPhone, Safari), direct sunlight, gloves or wet fingers.
- Arabic wording: not reviewed by a native Lebanese grower.
- Hosting on a real server, HTTPS, and slow mobile data. Everything ran on this computer.
- Screen readers and keyboard-only use.
- A server running for days, or with months of history.

## Known limits

- With sign-in on, the farmer signs in again each time the tab is closed.
- The page is not cached: with no connection to the server it cannot be opened.
- The camera check has no picture; the API provides none.
- History does not mark which points were simulated; the API does not say.

## Files

`web/` is the only folder the server publishes. `web/js/api.js` is the only file that knows the
API; `web/js/rules.js` holds the good/warning/bad and stale rules; `web/js/i18n.js` holds both
languages.
