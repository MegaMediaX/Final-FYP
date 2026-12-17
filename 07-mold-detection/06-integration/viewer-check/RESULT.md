# Viewer check (viewer/index.html), 2026-12-18

## Method
- Data: `fake_stream.py` (4 cycles, CAM1+CAM2) -> `frame_reader.py` -> `molddet2.run` -> `status_export.py` (scratch `.../scratchpad/w`). Real status.json is schema 2 (BASELINE_BUILDING).
- `molddet2.run` processed only CAM1 (CAM2 frames ignored, no annotated CAM2 image). Not investigated; molddet2 untouched. It gives a free "camera missing from status" case.
- Scenario status.js files derived from the real one: ok, active alarm (green), latched white alarm + degraded, degraded only, watering pause, watch, corrupt status.js (truncated), missing status.js, empty cameras list.
- Headless chromium (Playwright, localhost http.server on 127.0.0.1 over a scratch copy), viewports 1280x800 and 375x812, deviceScaleFactor 1, `cams=CAM1,CAM2`.
- Screenshots here: `desktop_latched_plus_degraded.png`, `phone_active_alarm.png`, `desktop_corrupt_status.png`.

## Results (after fixes)
| Check | Result |
|---|---|
| Page loads, console errors | PASS. Only errors: 404 for CAM2 annotated image (expected, see above) and, in the corrupt scenario, the deliberate script syntax error |
| Camera status shown (badge, last frame, action) | PASS |
| Active alarm, latched alarm, watch, degraded, paused states | PASS (distinct badge colours, alarm line with type/since/latched, watch regions, degraded reason) |
| Alarm never hidden by degraded | PASS. Latched white + degraded: red ALARM badge, red alarm banner, plus separate "degraded: low light" line. Before the fix the alarm badge stayed but the degraded reason was invisible |
| Missing / corrupt status | PASS after fix (see bug 3) |
| Layout desktop 1280 | PASS, no horizontal overflow |
| Layout phone 375 | PASS after fix (see bug 4) |

## Bugs found (all in viewer/index.html, fixed; original copy kept only in scratch)
1. Schema mismatch: viewer read `flagged_cells` ({cell,type}); molddet2 writes `flagged_regions` ({cells,label}), so flagged areas always showed "none" even during an alarm. Evidence: alarm scenario listed "flagged cells: none". Fix: read `flagged_regions` (and `watch_regions`), keep `flagged_cells` fallback.
2. Alarm latch and degraded info not shown: no latched/active/since, no `degraded_reason`, no message, no system-level banner. Fix: alarm line, degraded line, message, top banner with `system_status` (red when ALARM_*, amber for degraded/stale).
3. Missing or corrupt status.js showed "status: waiting" forever (silent), and a failed load kept the previous tick's status. Fix: clear `window.MOLD_STATUS` before each load; show UNAVAILABLE badges and banner; "NO STATUS" for a camera absent from status.json; flag "STALE" when `updated` is older than `?stale=` minutes (default 180).
4. Phone width: `.card img` max-width 420px caused horizontal overflow at 375px (scrollWidth > innerWidth). Fix: `max-width: min(420px,100%)`, card `box-sizing`/`max-width:100%`, smaller thumbs under 480px.

## Not changed / notes
- Pause and watch are shown only via the badge and watch list; PAUSED_WATERING gives no extra text beyond the camera message.
- Stale check relies on `updated` (wall time of the molddet2 run); replayed old folders will show as STALE, by design.
- `status.js` must be re-exported (status_export.py) after each run; the viewer does not read status.json directly.
