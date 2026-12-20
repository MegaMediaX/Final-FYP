# 22-presentation-redesign: chamber app redesign + examiner presentation (started 2026-12-19)

Owner: design-lead session. Since 2026-12-19 it also owns 20-iot/, 21-farmer-ui/ and the chamber deploy.

Live: release 4, one bay, https://oradion.tech/chamber/ (presentation: /chamber/present.html).
Rollback to release 3: on the server, in releases/3/20-iot/deploy, run
`FYP_TAG=3 docker compose -f compose.yaml -f compose.traefik.yaml up -d`
and, for two bays again, restore /etc/fyp-iot/fyp-iot.env.before-r4 first.

| Folder | Contents |
|---|---|
| `content/` | Story and numbers for the presentation, each with its source file |
| `design/` | Visual direction and working copy of the web app |
| `screens/` | Screenshots |
| `checks/` | Fact check, tests, review |

`design/web-before-redesign/` is the app as it was before the merge.
Second opinion status on the pages is one constant: `SECOND_OPINION` in `21-farmer-ui/web/js/present-status.js`.

## Release 5: "Check now" (2026-12-19)
- Live: https://oradion.tech/chamber/check.html (button in the app's camera panel). Contract: `20-iot/CHECK-NOW.md`.
- Laptop program: `20-iot/tools/check_agent.py`. Tests: `20-iot/tests/test_check.py`.
- Off until set up: camera key on the server, `ANTHROPIC_API_KEY` (second opinion), SMTP settings (e-mail).
- Rollback: in `/opt/fyp-iot/releases/4/20-iot/deploy`: `FYP_TAG=4 docker compose -f compose.yaml -f compose.traefik.yaml up -d`
- Server code before this change: `design/server-before-checknow/`.

## Release 6 (2026-12-20): review fixes, live
- All 16 screens fit 1366x768 and 1920x1080 without scrolling (short screens use tighter type; tall chapters shrink, floor 0.8).
- PageUp/PageDown (clicker) always change chapter; controls let go of focus after a mouse or touch press.
- New screens: "Objectives and method" (2) and "Conclusion" (14), from thesis 1.3 and 11.1. 15 chapters.
- "Check now" now in the map, the scenario, app, detector and next-steps text (built, not run with a real camera).
- Facts: 184 tests; app humidity "good" 85-90 % (was 85-95); new title; no weekday in the demo text.
- ai.html result cards, phone map hint, smoother demo data, check.html?start=1 starts only when a camera is online.
- Screenshot: shots/release6-live.png. Before-copy of web files: design/web-before-review-fixes/.
- Rollback: in /opt/fyp-iot/releases/5/20-iot/deploy: `FYP_TAG=5 docker compose -f compose.yaml -f compose.traefik.yaml up -d`
- Not done: team names and roles (need from Marven).
