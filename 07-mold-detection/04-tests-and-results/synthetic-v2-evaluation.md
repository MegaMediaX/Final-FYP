# Synthetic v2 evaluation, attempt 2 (fixed molddet2, v2b data)

17 Dec 2026. Evidence rung 1 only (design-v2 8.1): synthetic frames check logic, not real mold, fog or false-alarm rates.
Engine: `molddet2` after the code-review-v2 fixes, not edited. Data: `synthetic-v2b-data` (reference card, casing and pinning events, mushrooms in mold runs). Seeds: CAM1 101 (tune), CAM2 202 (test).
Frozen config: `03-code/configs/tuned-cam1.yaml`, SHA-256 `bd4647bb71204afdbd8131e875151a5ab9cef037b26cc97f4a1bff6e1f5d2a0d`, recorded in `tuning-log.md` before CAM2 was run, enforced with `--frozen-hash`. Tuned values: `s_min` 0.08, `f_G` 0.15, `k_w` 4, `A_min` 600, `g_on` 400 (only `s_min` moved from the design defaults, 0.10 to 0.08).
Command: `python evaluate2.py --config configs/tuned-cam1.yaml --frozen-hash bd46...0d --cams CAMn --runs ... [--events-name events_no_casing.csv] --engine-args "--fresh --no-images"` (via `tuning/final_runs.sh`). The earlier abandoned log and results are not used. Harness changes are listed in `tuning-log.md`. Bugs and oddities: `v2-bugs.md`.

## 1. Headline
| | CAM1 (tune) | CAM2 (test, run once) |
|---|---|---|
| False-alarm episodes, healthy 17-day run (2.43 camera-weeks) | 0 | 0 |
| ... per week, exact 95 % CI, one-sided 95 % upper bound | 0 [0, 1.52], upper 1.23 | 0 [0, 1.52], upper 1.23 |
| False-alarm episodes, card-fault runs (dirty, shadow, removed; 7.3 camera-weeks) | 0, 0, 0 | 0, 0, 0 |
| Mold events detected (with casing event) | 9/12 (0.75, CI [0.43, 0.95]) | 8/12 (0.67, CI [0.35, 0.90]) |
| Green events (peat and mycelium, 3 and 10 mm/day, centre and edge) | 8/8 (CI [0.63, 1.00]) | 8/8 (CI [0.63, 1.00]) |
| Cobweb events | 1/4 (CI [0.01, 0.81]) | 0/4 (CI [0.00, 0.60]) |
| Mushrooms wrongly alarmed (caps in flagged cells with no mold there) | 0 of 168 | 0 of 168 |
| Without the casing event (`events_no_casing.csv`) | 8/12, 0 false alarms | 8/12, 0 false alarms |

CAM1 was the tuning stream, so its numbers are optimistic by construction: tuning picked the setting that gave 0 false alarms and the one cobweb detection. CAM2 is the honest test. Result on CAM2: green is detected every time, cobweb never, and there were no false alarms. The CAM2 numbers are the better guide, and they are the same as CAM1 apart from that one cobweb event.

## 2. Tuning (CAM1 only; full table in `tuning-log.md`, 32 settings)
- Defaults already gave 0 false alarms on the healthy 17-day run, dirty and shadow runs, 1 on the card-removed run (a white alarm on day 11), green 8/8, cobweb 0/4.
- The earlier hint (raise `s_min` to help cobweb) is half true. 0.20 and 0.25 lift cobweb to 2/4 and leave green at 8/8, but from `s_min` 0.12 upward the healthy 17-day run and the shadow run each get a white false alarm at the start of fruiting. Priority was few false alarms, so those were rejected.
- `f_G` (0.10, 0.15, 0.20) changed nothing on CAM1. `k_w` 3 or 6, `A_min` 300 or 1200: no gain. `g_on` 800 or `k_w` 6 removes the cobweb detection.
- The only setting with 0 false alarms in all four no-mold runs and any cobweb detection was `s_min` 0.08 (1 event of 4). Neighbours 0.07 and 0.10 lose that event. This optimum is a single event wide and should not be read as robust.

## 3. Results by substrate, speed and start position (exact Clopper-Pearson 95 % CIs)
Events in a group are start positions, not independent replicates; intervals are exact for the binomial model and optimistic about generalisation. Only centre and edge starts exist in v2b (no corner, no 1 mm/day, no teal).

CAM1 (tune), with casing event:

| substrate @ mm/day | detected | exact 95 % CI | delay h median (min to max) |
|---|---|---|---|
| cobweb @ 10 | 0/2 | [0.00, 0.84] | n/a |
| cobweb @ 3 | 1/2 | [0.01, 0.99] | 95 (95 to 95, n=1) |
| green_mycelium @ 10 | 2/2 | [0.16, 1.00] | 21 (19 to 23, n=2) |
| green_mycelium @ 3 | 2/2 | [0.16, 1.00] | 12 (-1 to 25, n=2) |
| green_peat @ 10 | 2/2 | [0.16, 1.00] | 19 (19 to 19, n=2) |
| green_peat @ 3 | 2/2 | [0.16, 1.00] | 14 (4 to 25, n=2) |

| start position | detected | exact 95 % CI | delay h median (min to max) |
|---|---|---|---|
| centre | 5/6 | [0.36, 1.00] | 19 (-1 to 95, n=5) |
| edge | 4/6 | [0.22, 0.96] | 22 (19 to 25, n=4) |

| speed mm/day | detected | exact 95 % CI | delay h median (min to max) |
|---|---|---|---|
| 3 | 5/6 | [0.36, 1.00] | 25 (-1 to 95, n=5) |
| 10 | 4/6 | [0.22, 0.96] | 19 (19 to 23, n=4) |

Overall 9/12, exact 95 % CI [0.43, 0.95], one-sided lower bound 0.47.

CAM2 (test), with casing event:

| substrate @ mm/day | detected | exact 95 % CI | delay h median (min to max) |
|---|---|---|---|
| cobweb @ 10 | 0/2 | [0.00, 0.84] | n/a |
| cobweb @ 3 | 0/2 | [0.00, 0.84] | n/a |
| green_mycelium @ 10 | 2/2 | [0.16, 1.00] | 16 (16 to 17, n=2) |
| green_mycelium @ 3 | 2/2 | [0.16, 1.00] | 19 (18 to 20, n=2) |
| green_peat @ 10 | 2/2 | [0.16, 1.00] | 22 (21 to 24, n=2) |
| green_peat @ 3 | 2/2 | [0.16, 1.00] | 14 (-6 to 34, n=2) |

| start position | detected | exact 95 % CI | delay h median (min to max) |
|---|---|---|---|
| centre | 4/6 | [0.22, 0.96] | 18 (-6 to 24, n=4) |
| edge | 4/6 | [0.22, 0.96] | 20 (16 to 34, n=4) |

| speed mm/day | detected | exact 95 % CI | delay h median (min to max) |
|---|---|---|---|
| 3 | 4/6 | [0.22, 0.96] | 19 (-6 to 34, n=4) |
| 10 | 4/6 | [0.22, 0.96] | 19 (16 to 24, n=4) |

Overall 8/12, exact 95 % CI [0.35, 0.90], one-sided lower bound 0.39.

Reading: the 3 and 10 mm/day rows differ in delay by hours, not in rate. Start position makes no difference in rate (centre 4/6, edge 4/6 on CAM2). On CAM2 the spread of delay with start position is 1 to 3 h on three of the four green groups; for green_peat at 3 mm/day on CAM2 it is 40 h (centre -6 h, edge 34 h), which is a grid-position effect at slow speed that deserves a closer look but rests on two events. With 6 events per group the CIs are wide: at best the data say green detection is above 0.63 (lower end of the exact 95 % CI for 8/8 on one camera), not 100 %.

## 4. Delay
Green only (cobweb has one detected event, delay 95 h on CAM1 at 3 mm/day). Delay is hours from the first frame whose true mold area reaches 600 mm2 to the first alarm.
- CAM1, 8 events: min -1, quartiles 15 and 24, median 19, max 25 h.
- CAM2, 8 events: min -6, quartiles 17 and 22, median 19, max 34 h.
- Speed does not change delay (3 mm/day median 19-25, 10 mm/day median 19): it is set by the confirmation windows (3 ON frames, two 12 h half-windows, `span_min_h` 2) and by watering suppression, not by growth. Negative values mean the alarm preceded the 600 mm2 truth area.

## 5. False alarms per week
Primary figure: the healthy 17-day run, 0 episodes in 2.43 camera-weeks per camera. Exact Poisson 95 % CI for the rate [0, 1.52] per week, one-sided 95 % upper bound 1.23 per week, on each camera. This is a bound on this synthetic chamber model, not on a real chamber (rung 3 needs a real no-mold cycle). The four no-mold runs pooled (9.71 camera-weeks, upper bound 0.31 per week) share one bed, one disturbance timeline and mostly the same frames, so they are not independent and should not be used to tighten the bound.

## 6. Card faults (no-mold runs, 17 days each)
| run | CAM1 | CAM2 | behaviour |
|---|---|---|---|
| healthy | 0 alarms | 0 | no alarm; card checks fail only on fog frames (per the v2b README) |
| dirty card (yellowing and blotches from frame 144) | 0 | 0 | card FAIL, DEGRADED for 271 (CAM1) and 281 (CAM2) of 408 frames: the system stops judging and says so, no false alarm |
| shadow on half the white patch (6 h and 30 h) | 0 | 0 | no alarm |
| card removed 30 h | 0 | 0 | on CAM1 the card checks fail (uniformity, contrast), the engine runs in fallback and reports DEGRADED "clean or replace reference card" after 24 h; CAM2 not inspected in that detail; no alarm |
With the settings used during tuning (`s_min` 0.12 or more) the shadow run and the healthy run raised one white alarm each; at defaults the card-removed run raised one on day 11 after the card returned. These were mushroom and fruiting-colour effects, and the frozen config does not show them. DEGRADED is the common outcome of card trouble, which is the intended fail-safe but means no alarm can be raised while the card is bad.

## 7. Mushroom split
Per alarm episode and per cap, the tool `tuning/analyze_v2b.py` checks which cells were flagged against the truth masks and cap positions. Frozen config, both cameras, with and without casing: 0 alarm episodes on mushrooms, 0 of 168 caps per camera in flagged cells (12 caps in each of 4 no-mold runs plus 10 in each of 12 mold runs), and every one of the 17 detections sits on a cell with true mold and has the right type (GREEN for green mold, WHITE for the one cobweb). `without casing` (stage unknown, no pinning event, so no mushroom split): the same, 0 mushroom alarms. In the tuning runs the picture was different: at `s_min` 0.15 five of 12 caps per no-mold run lay in flagged cells, and the removed-card alarm was a mushroom-class episode, so the split is only as good as the tuned neutrality setting. Cap model limits: matte discs, no stipes, no flushes, so this is a weak test of the mushroom rule.
One related failure: a round cobweb disc was labelled `PROBABLE_MUSHROOM` for 3 h (`v2-bugs.md` item 1).

## 8. v1 against v2 (same v2b data, both cameras; v1 has no card handling, so the card is just part of the picture)
v1 was not re-tuned for v2b; v1 default and the v1 synthetic-tuned config (`configs/synthetic.yaml`) are shown.
| | no-mold alarm episodes per 17-day run (per week, 95 % CI) | events detected |
|---|---|---|
| v1 defaults, CAM1 | 10 each (4.1, [2.0, 7.6]) | 10/12 (cobweb 2/4) |
| v1 defaults, CAM2 | 7 each (2.9, [1.2, 5.9]) | 12/12 |
| v1 synthetic-tuned, CAM1 | 10 each | 8/12 (cobweb 0/4) |
| v1 synthetic-tuned, CAM2 | 0 | 8/12 (cobweb 0/4) |
| v2 frozen, CAM1 | 0 (upper 1.23 per week) | 9/12 |
| v2 frozen, CAM2 | 0 (upper 1.23 per week) | 8/12 |
v1 gets 12/12 on CAM2 only at 7 false alarms per 17 days; all of v1's alarms are WHITE and follow the fog and lighting timeline (identical episode counts in all four no-mold runs). v2 trades the cobweb recall v1 got for no false alarms. v1's CAM1 vs CAM2 difference (10 vs 0 with the same config) shows how threshold-edge it is. Source: `synthetic-v2b-results-v1.json`, `tuning/v1_on_v2b.py`.

## 9. Failures and plausible causes
1. Cobweb: 7 of 8 events missed (only CAM1 3 mm/day centre was found). The white rule rarely activates a sub-cell (max 1 active) although true area reaches 1.7 to 3.8k mm2; plausible causes are low cobweb contrast in the generator, the neutrality test on partly covered sub-cells, frequent watering suppression, and in one run the round cobweb disc being labelled a mushroom. Raising `s_min` buys cobweb at the price of white false alarms in fruiting.
2. Green detection is slow: median 19 h after the true area reaches 600 mm2, up to 34 h. About a quarter of the time the system is DEGRADED because of watering suppression (`v2-bugs.md` item 3).
3. Without the casing event the one cobweb detection on CAM1 (frame 165, 95 h delay) disappears; green is unaffected. The cause was not investigated (the stage becomes `unknown`).
4. The tuning optimum is fragile (one event) and tuned on 12 events.

## 10. What this does and does not prove
Does: on this generator, with a fixed ground truth, a config tuned on one camera and frozen kept its behaviour on a second camera with a different seed, card position and bed. No false alarms in about 10 camera-weeks of no-mold frames including fog, watering, white-balance wander, AE steps, 12 mushroom pins, and three card faults. Green mold of 8 to 8 events on each camera is found, at both growth speeds, centre or edge. The card faults degrade the system safely instead of causing alarms. The code paths for casing and no-casing events work. The v1 problem (alarms on every fog and lighting change) is gone on this data.
Does not: it says nothing about real mold, real cobweb (which is the case the design says needs real data), real fog, condensation, glare, camera drift, or a real watering schedule. The false-alarm bound is for the synthetic disturbance model; the 17-day cycle is one bed per camera, the four no-mold runs are not independent, and both cameras share the generator and its assumptions. Detection counts are 12 events per camera, 4 per substrate; a 0/4 or 8/8 result has CIs from 0 to 0.60 and from 0.63 to 1.00. The tuned value `s_min` 0.08 beat its neighbours by one event. No teal, no 1 mm/day, no corner starts. Mushrooms are discs. CAM2 was tested once with a frozen file, but the detector and the generator come from the same project and share assumptions, so generalisation to unseen real data is not shown. Real claims need rung 3 (a real no-mold cycle) and rung 4 (staged props).

Files: `tuning-log.md` (all settings), `tuning-log-abandoned.md`, `v2-bugs.md`, `synthetic-v2b-harness-report-CAM{1,2}[-nocasing].md`, `synthetic-v2b-results-*.json`, runs in `synthetic-v2b-run`, `synthetic-v2b-run-nocasing`, `synthetic-v2b-run-v1` (git-ignore candidates).
