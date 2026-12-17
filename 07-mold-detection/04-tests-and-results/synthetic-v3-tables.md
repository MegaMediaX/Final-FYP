## 0. Pre-registered criteria, scored once

| id | criterion | result | number (exact CI) |
|---|---|---|---|
| C0 | (implicit) the engine processes every scenario without crashing | FAIL | 6 of 69 runs crashed; CAM3/cobweb_bare_sharp_20mm_centre stopped after 391 of 408 frames; CAM3/cobweb_bare_soft_20mm_corner stopped after 390 of 408 frames; CAM3/cobweb_bare_soft_40mm_centre stopped after 293 of 408 frames; CAM3/cobweb_bare_soft_40mm_centre_wB stopped after 353 of 408 frames; CAM3/cobweb_bare_soft_5mm_corner stopped after 407 of 408 frames; CAM3/cobweb_myc_soft_10mm_corner stopped after 345 of 408 frames |
| C1 | No-mold alarm episodes = 0 (independent beds: nomold_A_17d on CAM3, CAM4, CAM5) | PASS | 0 ep / 7.29 cw = 0.00/wk, 95 % CI [0.00, 0.51], upper95 0.41/wk |
| C1b | (supplementary) alarm episodes on ALL no-mold, card-fault and white-control runs (not independent) | PASS | 0 ep / 41.29 cw = 0.00/wk, 95 % CI [0.00, 0.09], upper95 0.07/wk |
| C2 | Healthy runs: DEGRADED <= 5 % of frames, every run | FAIL | 6/10 runs pass; max 17.2 %, mean 6.3 % |
| C3 | Healthy runs: paused frames (frame_status SUPPRESSED_WATERING) <= physical time above 5 % darkening + 2 h per watering | PASS | 10/10 runs pass; total paused 1279 vs budget 1658 frames |
| C4a | REJECT_FOG > 0 on fog frames (every healthy run with fog) | PASS | 10/10 runs; REJECT_FOG on fog frames 286 of 660 fog-window frames |
| C4b | Re-anchors attributable to fog = 0 (re-anchor from 2 h before to 12 h after a fog window) | PASS | 0 fog-attributable of 0 re-anchors in healthy runs |
| C5a | Green recall not worse than v2b (8/8): all primary green/teal events (peat, mycelium, teal; 3, 10 mm/day; centre, edge, corner) | PASS | 18/18 (1.00) CI [0.81, 1.00] |
| C5b | Green median delay (hours from true area 600 mm2) below the v2b 19 h | PASS | 4 (min -5, max 21, n=18) |
| C5c | No green activation on wet casing: 0 alarms before the event in the wB runs and 0 ALARM_GREEN in all no-mold runs | PASS | wB pre-event alarms 0 (n=2 runs); ALARM_GREEN on no-mold runs 0 |
| C6a | Cobweb WATCH recall by speed (no numeric threshold was pre-registered; reported only, see section 5) | REPORTED | overall 27/32 (0.84) CI [0.67, 0.95] |
| C6b | PROBABLE_MUSHROOM on halo-rendered (soft) cobweb = 0 (cell-frames with true cobweb area and no cap in the cell) | FAIL | 69 cell-frames in 13/28 soft runs |
| C6c | Cobweb never raises an alarm (any ALARM_* episode at or after cobweb start, all cobweb runs) | PASS | 0 alarm episodes in 32 runs |
| C7 | White-evaluable share reported per run (standing metric) | REPORTED | healthy runs median 42.9 %, min 32.4 %, max 53.7 % |
| C8 | (from v2) mushrooms wrongly alarmed = 0 (caps in alarm-flagged cells with no true mold there) | PASS | 0 of 793 caps over 69 runs |

C2 failures: CAM3/nomold_B_17d 12.7 %; CAM3/nomold_C_17d 15.2 %; CAM3/nomold_D_17d 13.0 %; CAM5/nomold_B_17d 17.2 %

## 1. No-mold and white-control runs, per camera and per run

| cam | run | model | light | alarm ep | WATCH ep | WATCH/wk | DEGRADED % | paused frames (SUPPRESSED) | budget | PAUSED_WATERING sys % | REJECT_FOG on fog / fog frames | re-anchors (fog-attrib) | white-evaluable % | caps wrong / caps |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CAM3 | nomold_A_17d | A | old (harsh drift) | 0 | 0 | 0.00 | 0.0 | 118 | 126 | 35.3 | 22/60 | 0 (0) | 42.9 | 0/12 |
| CAM3 | nomold_B_17d | B | gentle | 0 | 0 | 0.00 | 12.7 | 145 | 190 | 32.1 | 21/60 | 0 (0) | 53.7 | 0/12 |
| CAM3 | nomold_C_17d | B | moderate 1.4x | 0 | 0 | 0.00 | 15.2 | 68 | 190 | 43.1 | 22/60 | 0 (0) | 32.4 | 0/12 |
| CAM3 | nomold_D_17d | B | old (harsh drift) | 0 | 0 | 0.00 | 13.0 | 148 | 190 | 34.8 | 22/60 | 0 (0) | 46.8 | 0/12 |
| CAM3 | nomold_E_17d | A | gentle | 0 | 1 | 0.41 | 0.0 | 118 | 126 | 33.1 | 21/60 | 0 (0) | 51.2 | 0/12 |
| CAM3 | nomold_card_17d | A | old (harsh drift) | 0 | 0 | 0.00 | 0.0 | 118 | 126 | 35.3 | 22/60 | 0 (0) | 42.9 | 0/12 |
| CAM3 | nomold_card_dirty_17d | A | old (harsh drift) | 0 | 3 | 1.24 | 52.9 | 75 | 126 | 18.6 | 13/60 | 0 (0) | 21.8 | 0/12 |
| CAM3 | nomold_card_removed_17d | A | old (harsh drift) | 0 | 0 | 0.00 | 12.3 | 106 | 126 | 29.4 | 22/60 | 0 (0) | 37.5 | 0/12 |
| CAM3 | nomold_card_shadow_17d | A | old (harsh drift) | 0 | 1 | 0.41 | 5.9 | 110 | 126 | 32.1 | 20/60 | 0 (0) | 44.1 | 0/12 |
| CAM3 | white_breakthrough | A | old (harsh drift) | 0 | 0 | 0.00 | 0.0 | 119 | 126 | 35.5 | 24/60 | 0 (0) | 43.1 | 0/12 |
| CAM3 | white_fruiting | A | old (harsh drift) | 0 | 6 | 2.47 | 0.0 | 105 | 126 | 31.1 | 22/60 | 0 (0) | 50.2 | 0/12 |
| CAM3 | white_harvest | A | old (harsh drift) | 0 | 0 | 0.00 | 0.0 | 112 | 126 | 33.6 | 32/60 | 0 (0) | 43.6 | 0/14 |
| CAM3 | white_pinclumps | A | old (harsh drift) | 0 | 0 | 0.00 | 0.0 | 129 | 126 | 35.8 | 26/60 | 0 (0) | 36.5 | 0/15 |
| CAM4 | nomold_A_17d | A | old (harsh drift) | 0 | 0 | 0.00 | 0.5 | 114 | 130 | 33.6 | 38/73 | 0 (0) | 40.4 | 0/12 |
| CAM4 | nomold_B_17d | B | gentle | 0 | 0 | 0.00 | 4.2 | 155 | 215 | 41.4 | 39/73 | 0 (0) | 44.6 | 0/12 |
| CAM5 | nomold_A_17d | A | old (harsh drift) | 0 | 1 | 0.41 | 0.0 | 124 | 134 | 32.8 | 40/77 | 0 (0) | 41.4 | 0/12 |
| CAM5 | nomold_B_17d | B | gentle | 0 | 0 | 0.00 | 17.2 | 171 | 231 | 33.8 | 39/77 | 0 (0) | 41.7 | 0/12 |

Per camera, independent beds (nomold_A_17d), alarm episodes:

- CAM3: 0 ep / 2.43 cw = 0.00/wk, 95 % CI [0.00, 1.52], upper95 1.23/wk
- CAM4: 0 ep / 2.43 cw = 0.00/wk, 95 % CI [0.00, 1.52], upper95 1.23/wk
- CAM5: 0 ep / 2.43 cw = 0.00/wk, 95 % CI [0.00, 1.52], upper95 1.23/wk

## 2. Split by light level and watering model (healthy no-mold runs, card healthy)

| group | runs | camera-weeks | alarm ep | alarm rate (exact) | WATCH ep/wk | DEGRADED % (mean, max) | paused % of frames (SUPPRESSED, mean) | PAUSED_WATERING sys % (mean) |
|---|---|---|---|---|---|---|---|---|
| light old (harsh drift) | 5 | 12.14 | 0 | 0 ep / 12.14 cw = 0.00/wk, 95 % CI [0.00, 0.30], upper95 0.25/wk | 0.08 | 2.7, 13.0 | 30.5 | 34.4 |
| light gentle | 4 | 9.71 | 0 | 0 ep / 9.71 cw = 0.00/wk, 95 % CI [0.00, 0.38], upper95 0.31/wk | 0.10 | 8.5, 17.2 | 36.1 | 35.1 |
| light moderate 1.4x | 1 | 2.43 | 0 | 0 ep / 2.43 cw = 0.00/wk, 95 % CI [0.00, 1.52], upper95 1.23/wk | 0.00 | 15.2, 15.2 | 16.7 | 43.1 |
| watering model A | 5 | 12.14 | 0 | 0 ep / 12.14 cw = 0.00/wk, 95 % CI [0.00, 0.30], upper95 0.25/wk | 0.16 | 0.1, 0.5 | 29.0 | 34.0 |
| watering model B | 5 | 12.14 | 0 | 0 ep / 12.14 cw = 0.00/wk, 95 % CI [0.00, 0.30], upper95 0.25/wk | 0.00 | 12.5, 17.2 | 33.7 | 37.1 |
| camera CAM3 | 6 | 14.57 | 0 | 0 ep / 14.57 cw = 0.00/wk, 95 % CI [0.00, 0.25], upper95 0.21/wk | 0.07 | 6.8, 15.2 | 29.2 | 35.6 |
| camera CAM4 | 2 | 4.86 | 0 | 0 ep / 4.86 cw = 0.00/wk, 95 % CI [0.00, 0.76], upper95 0.62/wk | 0.00 | 2.3, 4.2 | 33.0 | 37.5 |
| camera CAM5 | 2 | 4.86 | 0 | 0 ep / 4.86 cw = 0.00/wk, 95 % CI [0.00, 0.76], upper95 0.62/wk | 0.21 | 8.6, 17.2 | 36.2 | 33.3 |

## 3. Card faults (CAM3, no-mold, model A)

| run | alarm ep | WATCH ep | DEGRADED % | frame_status counts | caps wrong |
|---|---|---|---|---|---|
| nomold_card_dirty_17d | 0 | 3 | 52.9 | {"OK": 142, "REJECT_FOG": 13, "SUPPRESSED_WATERING": 75, "REJECT_LIGHTING": 3, "GLOBAL_EVENT": 1, "REJECT_NOCARD": 174} | 0/12 |
| nomold_card_removed_17d | 0 | 0 | 12.3 | {"OK": 236, "REJECT_FOG": 22, "SUPPRESSED_WATERING": 106, "REJECT_LIGHTING": 15, "GLOBAL_EVENT": 1, "REJECT_DARK": 28} | 0/12 |
| nomold_card_shadow_17d | 0 | 1 | 5.9 | {"OK": 256, "REJECT_FOG": 20, "SUPPRESSED_WATERING": 110, "REJECT_LIGHTING": 13, "GLOBAL_EVENT": 1, "REJECT_TINT": 8} | 0/12 |

## 4. Green and teal mold (alarm detection; delay from true area 600 mm2, hours)

| run | set | model | light | detected | type | delay h (600 mm2) | pre-event alarm ep |
|---|---|---|---|---|---|---|---|
| green_mycelium_10mm_centre | primary | A | old (harsh drift) | yes | GREEN | 20 | 0 |
| green_mycelium_10mm_corner | primary | A | old (harsh drift) | yes | GREEN | 19 | 0 |
| green_mycelium_10mm_edge | primary | A | old (harsh drift) | yes | GREEN | 21 | 0 |
| green_mycelium_3mm_centre | primary | A | old (harsh drift) | yes | GREEN | 8 | 0 |
| green_mycelium_3mm_corner | primary | A | old (harsh drift) | yes | GREEN | 5 | 0 |
| green_mycelium_3mm_edge | primary | A | old (harsh drift) | yes | GREEN | 5 | 0 |
| green_peat_10mm_centre | primary | A | old (harsh drift) | yes | GREEN | 20 | 0 |
| green_peat_10mm_centre_wB | sensitivity | B | gentle | yes | GREEN | 20 | 0 |
| green_peat_10mm_corner | primary | A | old (harsh drift) | yes | GREEN | 13 | 0 |
| green_peat_10mm_edge | primary | A | old (harsh drift) | yes | GREEN | 14 | 0 |
| green_peat_3mm_centre | primary | A | old (harsh drift) | yes | GREEN | 3 | 0 |
| green_peat_3mm_centre_wB | sensitivity | B | gentle | yes | GREEN | 4 | 0 |
| green_peat_3mm_corner | primary | A | old (harsh drift) | yes | GREEN | 4 | 0 |
| green_peat_3mm_edge | primary | A | old (harsh drift) | yes | GREEN | 3 | 0 |
| green_teal_10mm_centre | primary | A | old (harsh drift) | yes | GREEN | 0 | 0 |
| green_teal_10mm_corner | primary | A | old (harsh drift) | yes | GREEN | 1 | 0 |
| green_teal_10mm_edge | primary | A | old (harsh drift) | yes | GREEN | -1 | 0 |
| green_teal_3mm_centre | primary | A | old (harsh drift) | yes | GREEN | -5 | 0 |
| green_teal_3mm_corner | primary | A | old (harsh drift) | yes | GREEN | -3 | 0 |
| green_teal_3mm_edge | primary | A | old (harsh drift) | yes | GREEN | 3 | 0 |

Primary green runs (model A, old light), grouped. Events in a group are start positions and speeds of one bed, not independent replicates.

| substrate | detected (CP 95 %) | delay h median (min, max) |
|---|---|---|
| green/bare | 6/6 (1.00) CI [0.54, 1.00] | 8 (min 3, max 20, n=6) |
| green/mycelium | 6/6 (1.00) CI [0.54, 1.00] | 14 (min 5, max 21, n=6) |
| teal/bare | 6/6 (1.00) CI [0.54, 1.00] | -0 (min -5, max 3, n=6) |

| speed mm/day | detected (CP 95 %) | delay h median (min, max) |
|---|---|---|
| 10 | 9/9 (1.00) CI [0.66, 1.00] | 14 (min -1, max 21, n=9) |
| 3 | 9/9 (1.00) CI [0.66, 1.00] | 3 (min -5, max 8, n=9) |

| start position | detected (CP 95 %) | delay h median (min, max) |
|---|---|---|
| centre | 6/6 (1.00) CI [0.54, 1.00] | 6 (min -5, max 20, n=6) |
| corner | 6/6 (1.00) CI [0.54, 1.00] | 4 (min -3, max 19, n=6) |
| edge | 6/6 (1.00) CI [0.54, 1.00] | 4 (min -1, max 21, n=6) |

| all primary | detected (CP 95 %) | delay h median (min, max) |
|---|---|---|
| all | 18/18 (1.00) CI [0.81, 1.00] | 4 (min -5, max 21, n=18) |

| model/light of run (wB = B + gentle, sensitivity) | detected (CP 95 %) | delay h median (min, max) |
|---|---|---|
| A/v2 | 18/18 (1.00) CI [0.81, 1.00] | 4 (min -5, max 21, n=18) |
| B/gentle | 2/2 (1.00) CI [0.16, 1.00] | 12 (min 4, max 20, n=2) |

## 5. Cobweb: time-to-WATCH (white anomaly), NOT alarm detection

WATCH = first frame at or after the cobweb start (cropping phase) whose system_status is WATCH. Delay = hours from the true cobweb area reaching 300 / 600 / 1200 mm2 to that frame (negative = WATCH before the area was reached; WATCH can also come from non-cobweb causes, see the no-mold WATCH rate in section 1). 'alarm' = any ALARM_* episode at or after the cobweb start.

| run | edge | ground | rim mm | speed | position | model | engine crash | WATCH frame | delay h from 300 | from 600 | from 1200 | WATCH frames before start | 'white anomaly' msg frame | cobweb-attributed WATCH frame (post hoc) | attributed delay from 600 | alarm ep after start | PROB_MUSHROOM cell-frames on cobweb |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cobweb_bare_sharp_20mm_centre | sharp | bare |  | 20 | centre | A | CRASH at 391 | 367 | 30 | 25 | 19 | 0 | none | 368 | 26 | 0 | 0 |
| cobweb_bare_sharp_5mm_centre | sharp | bare |  | 5 | centre | A |  | none | n/a | n/a | n/a | 0 | none | none | n/a | 0 | 0 |
| cobweb_bare_soft_10mm_centre | soft | bare | 10.9 | 10 | centre | A |  | none | n/a | n/a | n/a | 0 | none | none | n/a | 0 | 0 |
| cobweb_bare_soft_10mm_centre_capcover | soft | bare | 7.4 | 10 | centre | A |  | 297 | 51 | 41 | 27 | 0 | 311 | 297 | 41 | 0 | 7 |
| cobweb_bare_soft_10mm_centre_wB | soft | bare | 13.0 | 10 | centre | B |  | 308 | 55 | 45 | 31 | 0 | 313 | 308 | 45 | 0 | 0 |
| cobweb_bare_soft_10mm_corner | soft | bare | 5.2 | 10 | corner | A |  | 353 | 28 | 18 | 5 | 0 | 359 | 355 | 20 | 0 | 0 |
| cobweb_bare_soft_10mm_edge | soft | bare | 9.1 | 10 | edge | A |  | 290 | 22 | 13 | 0 | 0 | 350 | 291 | 14 | 0 | 15 |
| cobweb_bare_soft_20mm_centre | soft | bare | 12.2 | 20 | centre | A |  | 313 | 33 | 28 | 21 | 0 | 315 | 313 | 28 | 0 | 2 |
| cobweb_bare_soft_20mm_corner | soft | bare | 11.6 | 20 | corner | A | CRASH at 390 | 292 | 18 | 13 | 6 | 0 | 311 | 292 | 13 | 0 | 3 |
| cobweb_bare_soft_20mm_edge | soft | bare | 10.8 | 20 | edge | A |  | 359 | 7 | 3 | -4 | 0 | 407 | 360 | 4 | 0 | 3 |
| cobweb_bare_soft_40mm_centre | soft | bare | 6.0 | 40 | centre | A | CRASH at 293 | 268 | 15 | 13 | 9 | 0 | none | 288 | 33 | 0 | 4 |
| cobweb_bare_soft_40mm_centre_wB | soft | bare | 9.1 | 40 | centre | B | CRASH at 353 | 318 | 15 | 13 | 9 | 0 | 336 | 318 | 13 | 0 | 0 |
| cobweb_bare_soft_40mm_corner | soft | bare | 8.9 | 40 | corner | A |  | 337 | 8 | 6 | 2 | 0 | 352 | 337 | 6 | 0 | 4 |
| cobweb_bare_soft_40mm_edge | soft | bare | 5.5 | 40 | edge | A |  | 346 | 3 | 1 | -2 | 0 | 361 | 346 | 1 | 0 | 3 |
| cobweb_bare_soft_5mm_centre | soft | bare | 5.2 | 5 | centre | A |  | none | n/a | n/a | n/a | 0 | none | none | n/a | 0 | 0 |
| cobweb_bare_soft_5mm_centre_wB | soft | bare | 8.3 | 5 | centre | B |  | none | n/a | n/a | n/a | 0 | none | none | n/a | 0 | 0 |
| cobweb_bare_soft_5mm_corner | soft | bare | 7.6 | 5 | corner | A | CRASH at 407 | 313 | 66 | 47 | 20 | 0 | none | 313 | 47 | 0 | 0 |
| cobweb_bare_soft_5mm_edge | soft | bare | 13.5 | 5 | edge | A |  | 389 | 33 | 14 | -11 | 0 | 407 | 389 | 14 | 0 | 0 |
| cobweb_myc_sharp_20mm_centre | sharp | mycelium |  | 20 | centre | A |  | 294 | 0 | -5 | -12 | 4 | 314 | 294 | -5 | 0 | 0 |
| cobweb_myc_sharp_5mm_centre | sharp | mycelium |  | 5 | centre | A |  | 294 | -6 | -25 | -51 | 4 | none | 294 | -25 | 0 | 0 |
| cobweb_myc_soft_10mm_centre | soft | mycelium | 10.0 | 10 | centre | A |  | 345 | 15 | 6 | -7 | 6 | 352 | 349 | 10 | 0 | 0 |
| cobweb_myc_soft_10mm_corner | soft | mycelium | 12.0 | 10 | corner | A | CRASH at 345 | 260 | 14 | 4 | -10 | 2 | 268 | 260 | 4 | 0 | 3 |
| cobweb_myc_soft_10mm_edge | soft | mycelium | 7.1 | 10 | edge | A |  | 348 | 14 | 3 | -11 | 6 | 357 | 352 | 7 | 0 | 4 |
| cobweb_myc_soft_20mm_centre | soft | mycelium | 5.8 | 20 | centre | A |  | 343 | 9 | 5 | -2 | 6 | 351 | 349 | 11 | 0 | 0 |
| cobweb_myc_soft_20mm_corner | soft | mycelium | 6.5 | 20 | corner | A |  | 294 | -3 | -8 | -15 | 4 | 339 | 294 | -8 | 0 | 12 |
| cobweb_myc_soft_20mm_edge | soft | mycelium | 12.1 | 20 | edge | A |  | 318 | 8 | 2 | -5 | 6 | 339 | 318 | 2 | 0 | 0 |
| cobweb_myc_soft_40mm_centre | soft | mycelium | 9.4 | 40 | centre | A |  | 350 | 4 | 2 | -2 | 6 | 388 | 354 | 6 | 0 | 0 |
| cobweb_myc_soft_40mm_corner | soft | mycelium | 5.9 | 40 | corner | A |  | 348 | 3 | 1 | -3 | 6 | 361 | 349 | 2 | 0 | 3 |
| cobweb_myc_soft_40mm_edge | soft | mycelium | 8.7 | 40 | edge | A |  | 359 | 6 | 3 | 0 | 6 | 388 | 359 | 3 | 0 | 0 |
| cobweb_myc_soft_5mm_centre | soft | mycelium | 13.9 | 5 | centre | A |  | 270 | 1 | -18 | -44 | 2 | 354 | 270 | -18 | 0 | 0 |
| cobweb_myc_soft_5mm_corner | soft | mycelium | 5.0 | 5 | corner | A |  | none | n/a | n/a | n/a | 6 | none | none | n/a | 0 | 0 |
| cobweb_myc_soft_5mm_edge | soft | mycelium | 8.5 | 5 | edge | A |  | 344 | 27 | 5 | -22 | 6 | 367 | 350 | 11 | 0 | 6 |

| speed mm/day (primary soft runs) | WATCH after start (CP 95 %) | delay h from 600 mm2 median (min, max) | alarms | white-evaluable share after 600 mm2 (median) |
|---|---|---|---|---|
| 05 | 4/6 (0.67) CI [0.22, 0.96] | 10 (min -18, max 47, n=4) | 0 | 44.1 % |
| 10 | 6/7 (0.86) CI [0.42, 1.00] | 10 (min 3, max 41, n=6) | 0 | 53.4 % |
| 20 | 6/6 (1.00) CI [0.54, 1.00] | 4 (min -8, max 28, n=6) | 0 | 58.4 % |
| 40 | 6/6 (1.00) CI [0.54, 1.00] | 2 (min 1, max 13, n=6) | 0 | 75.8 % |

Cobweb-attributed WATCH (post hoc, defined after seeing that mycelium backdrops carry WATCH before the cobweb starts): first WATCH-labelled cell that is or touches a cell with true cobweb area, at or after the cobweb start. 'complete' = runs where the engine did not crash. Delay from true area 600 mm2.

| group | attributed WATCH, all runs (CP 95 %) | attributed WATCH, complete runs only | delay h median (min, max), all | system WATCH any time after start, all runs |
|---|---|---|---|---|
| speed 5 | 5/8 (0.62) CI [0.24, 0.91] | 4/7 (0.57) CI [0.18, 0.90] | 11 (min -25, max 47, n=5) | 5/8 (0.62) CI [0.24, 0.91] |
| speed 10 | 6/7 (0.86) CI [0.42, 1.00] | 5/6 (0.83) CI [0.36, 1.00] | 12 (min 4, max 41, n=6) | 6/7 (0.86) CI [0.42, 1.00] |
| speed 20 | 8/8 (1.00) CI [0.63, 1.00] | 6/6 (1.00) CI [0.54, 1.00] | 8 (min -8, max 28, n=8) | 8/8 (1.00) CI [0.63, 1.00] |
| speed 40 | 6/6 (1.00) CI [0.54, 1.00] | 5/5 (1.00) CI [0.48, 1.00] | 4 (min 1, max 33, n=6) | 6/6 (1.00) CI [0.54, 1.00] |
| bare ground (soft, primary) | 11/13 (0.85) CI [0.55, 0.98] | 8/10 (0.80) CI [0.44, 0.97] | 14 (min 1, max 47, n=11) | 11/13 (0.85) CI [0.55, 0.98] |
| mycelium ground (soft, primary) | 11/12 (0.92) CI [0.62, 1.00] | 10/11 (0.91) CI [0.59, 1.00] | 4 (min -18, max 11, n=11) | 11/12 (0.92) CI [0.62, 1.00] |
| sharp edge (4 contrast runs) | 3/4 (0.75) CI [0.19, 0.99] | 2/3 (0.67) CI [0.09, 0.99] | -5 (min -25, max 26, n=3) | 3/4 (0.75) CI [0.19, 0.99] |
| all primary soft | 22/25 (0.88) CI [0.69, 0.97] | 18/21 (0.86) CI [0.64, 0.97] | 8 (min -18, max 47, n=22) | 22/25 (0.88) CI [0.69, 0.97] |

| edge type (all non-wB runs) | WATCH after start (CP 95 %) | delay h from 600 mm2 median (min, max) | alarms | white-evaluable share after 600 mm2 (median) |
|---|---|---|---|---|
| sharp/bare | 1/2 (0.50) CI [0.01, 0.99] | 25 (min 25, max 25, n=1) | 0 | 59.1 % |
| sharp/mycelium | 2/2 (1.00) CI [0.16, 1.00] | -15 (min -25, max -5, n=2) | 0 | 72.4 % |
| soft/bare | 11/13 (0.85) CI [0.55, 0.98] | 13 (min 1, max 47, n=11) | 0 | 48.6 % |
| soft/mycelium | 11/12 (0.92) CI [0.62, 1.00] | 3 (min -18, max 6, n=11) | 0 | 72.8 % |

| start position (primary soft) | WATCH after start (CP 95 %) | delay h from 600 mm2 median (min, max) | alarms | white-evaluable share after 600 mm2 (median) |
|---|---|---|---|---|
| centre | 7/9 (0.78) CI [0.40, 0.97] | 6 (min -18, max 41, n=7) | 0 | 54.5 % |
| corner | 7/8 (0.88) CI [0.47, 1.00] | 6 (min -8, max 47, n=7) | 0 | 55.4 % |
| edge | 8/8 (1.00) CI [0.63, 1.00] | 3 (min 1, max 14, n=8) | 0 | 72.8 % |

| ground (primary soft) | WATCH after start (CP 95 %) | delay h from 600 mm2 median (min, max) | alarms | white-evaluable share after 600 mm2 (median) |
|---|---|---|---|---|
| bare | 11/13 (0.85) CI [0.55, 0.98] | 13 (min 1, max 47, n=11) | 0 | 48.6 % |
| mycelium | 11/12 (0.92) CI [0.62, 1.00] | 3 (min -18, max 6, n=11) | 0 | 72.8 % |

| model/light | WATCH after start (CP 95 %) | delay h from 600 mm2 median (min, max) | alarms | white-evaluable share after 600 mm2 (median) |
|---|---|---|---|---|
| A/v2 | 25/29 (0.86) CI [0.68, 0.96] | 5 (min -25, max 47, n=25) | 0 | 61.1 % |
| B/gentle | 2/3 (0.67) CI [0.09, 0.99] | 29 (min 13, max 45, n=2) | 0 | 58.6 % |

| soft vs sharp (matched: centre, 5 and 20 mm/day, bare and mycelium) | WATCH after start (CP 95 %) | delay h from 600 mm2 median (min, max) | alarms | white-evaluable share after 600 mm2 (median) |
|---|---|---|---|---|
| sharp | 3/4 (0.75) CI [0.19, 0.99] | -5 (min -25, max 25, n=3) | 0 | 65.4 % |
| soft | 3/4 (0.75) CI [0.19, 0.99] | 5 (min -18, max 28, n=3) | 0 | 61.4 % |

## 6. White negative controls (CAM3)

| run | alarm ep | WATCH ep | WATCH frames | caps wrong | caps in WATCH cells with no mold |
|---|---|---|---|---|---|
| white_breakthrough | 0 | 0 | 0 | 0/12 | 0 |
| white_fruiting | 0 | 6 | 67 | 0/12 | 4 |
| white_harvest | 0 | 0 | 0 | 0/14 | 0 |
| white_pinclumps | 0 | 0 | 0 | 0/15 | 0 |

## 7. Mushrooms and pre-event alarms in mold runs

Caps in alarm-flagged cells with no true mold there: 0 of 793 caps over 69 runs. Caps in WATCH cells with no true mold (WATCH is a lesser flag): 46.
Alarm episodes before the event started in green/teal/cobweb runs (false alarms on the no-mold stretch): 0 in 52 runs.

## 8. Where the time goes (all runs, frame and system status counts)

| system_status | frames | % |
|---|---|---|
| OK | 10087 | 40.3 |
| PAUSED_WATERING | 7751 | 31.0 |
| ALARM_GREEN | 2969 | 11.9 |
| BASELINE_BUILDING | 1807 | 7.2 |
| WATCH | 1525 | 6.1 |
| DEGRADED | 864 | 3.5 |

| frame_status | frames | % |
|---|---|---|
| OK | 14371 | 57.5 |
| SUPPRESSED_WATERING | 7618 | 30.5 |
| REJECT_FOG | 1775 | 7.1 |
| REJECT_LIGHTING | 894 | 3.6 |
| REJECT_NOCARD | 176 | 0.7 |
| REJECT_TINT | 134 | 0.5 |
| REJECT_DARK | 28 | 0.1 |
| GLOBAL_EVENT | 7 | 0.0 |

Healthy no-mold runs only (10 runs, 4080 frames): frame_status OK 55.0 %, SUPPRESSED_WATERING 31.3 %, REJECT_FOG 7.0 %, REJECT_LIGHTING 5.5 %, REJECT_TINT 1.0 %, GLOBAL_EVENT 0.1 %.
system_status OK 53.6 %, PAUSED_WATERING 35.5 %, DEGRADED 6.3 %, BASELINE_BUILDING 4.6 %, WATCH 0.0 %.

## 9. No-casing variant (no-mold beds only, events_no_casing.csv)

| cam | run | alarm ep | WATCH ep | DEGRADED % | paused frames | caps wrong |
|---|---|---|---|---|---|---|
| CAM3 | nomold_A_17d | 0 | 0 | 0.0 | 118 | 0/12 |
| CAM3 | nomold_B_17d | 0 | 0 | 12.7 | 145 | 0/12 |
| CAM3 | nomold_C_17d | 0 | 0 | 15.2 | 68 | 0/12 |
| CAM3 | nomold_D_17d | 0 | 0 | 13.0 | 148 | 0/12 |
| CAM3 | nomold_E_17d | 0 | 1 | 0.0 | 118 | 0/12 |
| CAM3 | nomold_card_17d | 0 | 0 | 0.0 | 118 | 0/12 |
| CAM3 | nomold_card_dirty_17d | 0 | 3 | 52.9 | 75 | 0/12 |
| CAM3 | nomold_card_removed_17d | 0 | 0 | 12.3 | 106 | 0/12 |
| CAM3 | nomold_card_shadow_17d | 0 | 1 | 5.9 | 110 | 0/12 |
| CAM4 | nomold_A_17d | 0 | 0 | 0.5 | 114 | 0/12 |
| CAM4 | nomold_B_17d | 0 | 0 | 4.2 | 155 | 0/12 |
| CAM5 | nomold_A_17d | 0 | 1 | 0.0 | 124 | 0/12 |
| CAM5 | nomold_B_17d | 0 | 0 | 17.2 | 171 | 0/12 |

Independent beds (nomold_A_17d) without the casing event: 0 ep / 7.29 cw = 0.00/wk, 95 % CI [0.00, 0.51], upper95 0.41/wk
