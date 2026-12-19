# Fact check: interactive walkthrough (present.html, ai.html)

Date: 19 Dec 2026. Read-only check of `design/web/present.html`, `js/present*.js`, `ai.html` and the index card,
against the sources named below. Nothing was run except reading code and JSON. `content/STORY.md` was not used.

## Sources used
- `15-mold-v3/07-proof-of-concept/locked-run-1/result.json` (healthy-only detector, controls, M18K)
- `15-mold-v3/03-results/locked-run-1/result.json` (supervised v3, variants A and B)
- `16-thesis/THESIS-v3.md` (Tables 3, 7–10, 13, 16, 18–22, 24, 26), `14-review-fixes/results-register.md`
- `15-mold-v3/04-reports/POC-REPORT.md`, `ML-HANDOFF.md`, `01-data/DATASETS.md`, `06-better-approach/RANKING.md`
- `20-iot/INDEX.md`, `API.md`, `sketch/fyp_iot_client/fyp_core.h`, `server/server.py`
- `18-firmware-sim/REPORT.md`, `09-firmware-review/` (README, INDEX)
- `15-mold-v3/09-demo-tuesday/` (DEMO-SCRIPT.md, INDEX.md, second_opinion.py, live_demo.py, demo_lib.py, tests)

## What was checked, and found right
- **Results chapter (every value and 95 % CI)** against the two result files: healthy-only D-ZEN 0.999 (0.998–1.000),
  650/652, 6/167 (0.013–0.077); D-MEND 0.782 (0.717–0.843), 24/128 (0.124–0.266), 4/89 (0.012–0.111); N = 20/50 means
  0.646/0.713 and D-ZEN 0.996/0.986/0.053; D-HF 0.35 (0.00–0.75), 0/4, 0/5; M18K 35/45, 2 of 3 blocks, 62–84 %;
  controls C1 0.426 (0.351–0.504), 0/128, 1/89 and C2 0.816 (0.785–0.844), 431/652, 14/167, bacterial blotch 36/167.
  v3: A D-ZEN 1.000, recall 1.000 (0.994–1.000), FA 0.066 (0.033–0.115); A D-MEND 0.625 (0.548–0.699), 0.852, 0.820;
  B D-MEND 0.893 (0.843–0.937), 0.711, 0.090; A D-HF all 5 healthy flagged; A M18K 95.6 %, 3/3. Colour v2.2: AUC 0.598
  (0.477–0.693), 6/74, 4/40, 2/57 (thesis Table 20). All match. ai.html numbers match.
- **Control-rule playground** against the bench firmware (thesis Tables 7–9) and `fyp_core.h`: fans on CO₂ > 1000 or
  RH > 95, off CO₂ < 800 and RH < 90; humidifier < 85 / ≥ 90; cooler > 24 / ≤ 21, 180 s; pump < 60 %, 5 s, 600 s,
  144 a day; 180 s CO₂ warm-up; starts in AUTO. Hysteresis logic matches. "Probe pulled out" → pulse matches the bench
  firmware (finding 08).
- **Command checker** against `fyp_core.h` and API.md §3/§6: cooler refused < 18 °C or with no temperature, 180 s
  minimum; humidifier refused ≥ 98 % RH or no RH; pump 1–30 s, refused at soil ≥ 95 %, 60 s gap, 60 s an hour; off
  never refused; MANUAL ends at 900 s, 60 s without the server, or reboot. All match.
- **Scenarios**: humidity drop (66 % RH relay switch on 16 Dec, no humidifier wired), camera (no camera, link to app
  not written), offline (30 s BOARD_OFFLINE alarm in API.md; 60 s link-loss in `LINK_LOST_MS`), probe (36 pulses,
  180 s in 6 h, `18-firmware-sim/REPORT.md` B3). All consistent with the code and reports.
- **Bench and calculated values** (thesis Tables 3, 13, 24): probe pairs, DHT22, CO₂, relay 11 Dec, pump 15 Dec without
  its 2 A fuse, camera self-test 7 Dec, 15.6 A / 187 W / 63 W, 25 W and 32 W heat gain, dew point, battery.
- **Firmware chapter**: 85 tests 99.8 %, 12 findings, 13 patches, 200 tests 99.7 %, 11 document mismatches, 18
  sketches on cores 2.0.17 and 4.0.0, combined fixes compile, 13 scenarios 99 checks 94/5 (4 bugs), ranking 01, 02,
  08, 04, reset-loop trade-off.
- **Server/app**: 172 tests, every 2 s, HMAC-SHA256, plain HTTP, open mode refuses control (403 read_only), 127-test
  Wi-Fi mock, 320 px.
- **Mold path**: v1 (48 cells, 1,200 sub-cells, 0.98/0.73/0.42, 3.7 a week, 67 of 291, AUC 0.64, 3 critical / 7 high),
  v2 hue 80–200°, 338 tests, v3 (8 candidates, 0.9991–0.9999, EfficientNet-B0, 8 deviations), research prototype
  (0.78/0.70/0.62, 0.38, withdrawn comparison), "advised against" list (RANKING.md "Do NOT build").
- **Datasets**: split counts sum correctly (3,195; 761; 240; 150), test group counts, D-MEND 299/147/315, 55/15/30 hash
  split, licences as recorded.
- **Status badges**: second opinion is `planned` with "built, not yet confirmed working" everywhere, dashed on the map,
  every verdict labelled as an illustration. One bay throughout. Credit line uses the agreed wording.
- **Public-page hygiene**: no personal names, addresses, e-mails, keys or tokens in the walkthrough files; no photos or
  external images (all SVG drawn in code); no third-party fonts.

## What was fixed (minimal edits)
1. `present-rules.js`: fans and humidifier said "Checked every 30 s". The firmware decides every 1 s; 30 s is the
   minimum time between switches. Now "At least 30 s between switches."
2. `present-results.js`: every row was drawn against the healthy-only pass marks (0.85 / 0.75 / 0.20). The same-site
   v3 test had stricter marks (AUC ≥ 0.95, recall ≥ 0.90, FA ≤ 0.10), the v3 M18K test FA ≤ 0.15, and the colour check,
   controls and healthy-only M18K row had no such gate. Added per-row marks; lead text says so, adds the AUC lower-bound
   mark, and notes that the cabin set has no green mold.
3. `present-results.js` and `ai.html`: "Mold found 650 of 652" on D-ZEN. That set has no mold label: the 652 groups are
   four diseases, one bacterial (the project's own second-opinion code labels bacterial blotch "NOT MOLD"). Now
   "Mold or disease found" / "diseased groups found".
4. `present-datasets.js`: "150 of 2,121 photos" — 2,121 appears in no source; removed. Dataset credit lacked the
   Mendeley authors, titles and DOIs; full CC BY credit added (from thesis refs [23], [24], [36]).
5. `present-scenarios.js`: the second-opinion panel listed "Sent per check: …" under **Shown**, although no call has
   ever been made. Now "In the code, each check would send: …".
6. `present-status.js`: "26 demo tests" — only 12 cover the second opinion (fake client); 26 is the whole demo suite.
   Reworded. (Whether they pass was not run.)
7. `present-hardware.js`: pull-down 107–118 min was put under "5 cm insulation" (107 is 5 cm, 118 is 2 cm); the 63 W
   needs a cold-side fan; battery 25–27 min is full discharge (12–13 min at 50 %). Clarified.
8. `present-path.js`: "97 % coverage" applies to the detector package only, not all 338 tests. Clarified.
9. `present-server.js`: checker now states it assumes MANUAL with remote commands on (off by default).
10. `present-results.js` header comment pointed at STORY.md; now points at the thesis tables and result files.

## Still doubtful (not changed)
- **Thesis disagrees with the page on firmware fixes.** THESIS-v3 (abstract, §6, §9) says the fixes are "uncompiled";
  the page says they were compiled and simulated (true per `18-firmware-sim/REPORT.md`, 19 Dec). An examiner reading
  both will see a contradiction; update the thesis.
- **Thesis abstract says the software was "carried out largely by AI agents".** The page uses "the team, with the
  assistance of outside help". The two documents do not say the same thing; decide which wording the examiners get.
- **Bays.** The page says one bay; the server defaults to 2 bays (`--bays`, API.md example `bay_count: 2`). Check the
  public demo runs with `--bays 1`, or an examiner opening the live app may see "Bay 2".
- **Tuesday demo.** The page says "live camera on the team's own bay" (owner said "owner's own bay"). DEMO-SCRIPT plans a
  USB webcam/phone, a stand-in object and a sticker or cotton tuft as the "change" (no real mold), and the ESP32-CAM is
  *not* connected. If asked "did it detect mold live?", the honest answer is no: a sticker. Not yet rehearsed per script.
- **Second opinion.** It sends 8 public photos and the flagged photo to an external API per alarm. Sending the CC BY
  photos to a third party is probably fine but is redistribution; the Mendeley licence was "as recorded" (API gave 502
  when re-checked, DATASETS.md), so re-verify it in a browser.
- **M18K** image licence is unconfirmed; the page shows only derived numbers, which seems acceptable.
- **Map link "camera commands (open design)"** runs camera board → control board. The thesis describes the camera board
  commanding the ESP32-CAMs, not the sensor board. Could not confirm a board-to-board link in the sources.
- **Partner's bench work.** Thesis item 6 still has "[TO FILL: confirm with the partner who did what … record the
  partner's consent]". The page presents the partner's bench results and firmware publicly without that consent noted.
- **App claims** (English/Arabic, Now/Settings/Controls, 320 px) are from `21-farmer-ui/INDEX.md`, not in the source list.
- **172 server tests, 26 demo tests, 85/200 model tests** are as recorded in the sources; none was re-run here.
- **"Pass marks written before scoring"**: true per protocol, but timestamps are self-asserted and the healthy-only
  method was chosen after the v3 results (the page says this in Limits and ch. 8).

## Where an examiner could catch the student out
- D-ZEN "PASS" is on a set with no green mold and one cabin/light; recall includes a bacterial disease.
- The supervised v3 same-site AUC 1.000 must always be quoted with the new-site 0.625 FAIL (the page does pair them).
- Nothing was ever scored on a photo from the box; the control loop was never closed; the cooler never powered.
- Thesis vs page contradictions above (compiled fixes; AI wording).
