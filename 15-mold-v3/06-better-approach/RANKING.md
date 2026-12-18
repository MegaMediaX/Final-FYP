# RANKING: what would actually work on Marven's own chamber camera (Opus synthesis, 2026-12-18)
Inputs: research/R1-R4, prototype/REPORT.md, results.json, patchcore_proto.py, ../04-reports/FINAL-REPORT.md, ../05-reviews/opus-final-audit.md, ../00-protocol/DEVIATIONS.md.
Nothing was trained or scored for this file. No TEST image was opened. 8 numeric claims were re-checked against their URLs (list at the end).

**The main fact.** No source found by R1-R4 tested mold detection on a mushroom bed or chamber camera, and none tested cross-camera transfer. The only numbers measured on mushroom photos are this project's own: the v3 locked run and the VAL-only prototype. Both use public photos, not Marven's camera. **No row below has a measured number for his chamber.** Every accuracy figure is either a proxy from another domain or a measurement on public mushroom photos.

## Evidence grades used here
- **A**: measured on frames from Marven's chamber camera. Today no row qualifies.
- **B**: measured in this project on public mushroom-cultivation photos with a held-out split (Zenodo cabin, Mendeley bags). Not his camera.
- **C**: peer-reviewed paper or preprint on other data (industrial parts, leaves, agar, grain). I re-checked the number or R1-R4 marked it as opened.
- **D**: no measurement. This covers speculation, search-snippet-only numbers and vendor claims.

## 1. Every approach
"Nitro" is the RTX 3060 6 GB laptop. The ESP32's role is noted in each row; it runs none of the vision models.

| # | Approach | Expected accuracy (cited/measured, else unknown) | Data needed from his chamber | Runs on | Effort (days) | Evidence | Main failure mode |
|---|---|---|---|---|---|---|---|
| 1 | Healthy-only anomaly detection: PatchCore (ResNet50, prototype exists) / AnomalyDINO (DINOv2-S) | **Measured, B:** Mendeley bags, VAL, bank from the same domain: cluster AUC 0.78 [0.69-0.87] with 164 healthy photos, 0.70 with 50, 0.62 with 20. Zenodo 0.995 (easy scene). Bank from a different camera: 0.38 (worse than chance). **C:** AnomalyDINO MVTec 1-shot 96.6; PatchCore drops from 91.6 to 74.4 AUROC under drift. **Chamber: unknown** | 200+ healthy frames over at least 10 days, all lighting states and growth stages. About 20 labelled mold events to set and test a threshold | Nitro (1.5 GB GPU peak measured). ESP32 only captures | 2-4 (code exists) | B (bags) / C | Normal growth, misting, harvest and lights look anomalous. White early mold sits on white mycelium. The threshold drifts |
| 2 | Few-shot embedding classifier: frozen DINOv2/OpenCLIP plus logistic regression or kNN, 30-100 of his labelled photos | **Unknown for mushrooms.** C: YOLO11 trained on 10 images per class reached 77.3% vs 54.9% for the best VLM (372 agricultural datasets). CLIP 16-shot on PlantDoc: 41-59% (many classes). Nearest B: v3 supervised in-domain (variant B, 415 Mendeley TRAIN photos) AUC 0.893 but recall 0.711, so its gate FAILED | 30-100 labelled frames, with at least 15-20 mold events per class, split by day/bed | Nitro (under 1 GB). ESP32 captures | 1-2 | C / D | Needs real mold labels he may not have yet. Mycelium and pins get confused with mold. Near-duplicate frames inflate CV |
| 3 | Fine-tune v3 C5 (EfficientNet-B0) with 20-100 of his photos | **Unknown.** B: even with all 415 in-domain photos, variant B recall was 0.711 (FAIL). C5 flags 95.6% of healthy M18K photos. C: few-shot domain adaptation adds about 8.5 F1 on leaves | 20-100 labelled frames, both classes | Nitro to train. ESP32 no | 2-3 | B (negative) / C | Carries C5's Zenodo-cabin shortcuts. Overfits 20-100 photos. No better than option 2 and costs more |
| 4 | VLM second-stage check on flagged frames only (gemma3:4b / qwen2.5vl:3b local, or a hosted model) | **Unknown for mushrooms.** C: open VLMs 54.9% multiple-choice on agricultural data. Tomato healthy vs spot: Gemma 75.2%, rising to 86.8% with one example image per class. LeafBench GPT-4o 92.5% healthy-vs-diseased (R2-opened, not re-checked) | 0 to build. Its effect must be measured on #1's false alarms and true alarms | Nitro (3-4B fits). Hosted needs internet. ESP32 no | 1 | C | Hallucinates in both directions and calls white mycelium or pins "mold". Results vary between runs |
| 5 | Aligned change over time on the fixed camera: ECC registration, per-time-of-day per-patch baselines, static bed/mushroom ROI masks, persistence rule | **Unknown, D.** C (agar, smartphone): early mold is hard to see. MoldVision F1 38.8% on days 1-2 vs 92.1% on days 3-5 | 2-4 weeks of healthy frames at fixed times. Mold only for evaluation | Nitro. ESP32 captures with locked exposure and could log coarse block colour | 3-5 | D (components C) | Growing mushrooms are real change. Misting, fog and lights cause false changes. Needs masks plus persistence |
| 6 | Segmentation plus growth rate (classic colour/texture or SAM2/PerSAM; cap segmenter from M18K/Mendeley data) | **Unknown for mold.** C: pixel classifiers for lesion growth on pea/Petri dish, balanced accuracy above 0.82 (R3-opened). M18K caps Mask R-CNN AP 0.866, which is caps, not mold (R3, not re-checked) | 20-50 hand-outlined mold masks, or 20-100 cap masks | Nitro (GPU for SAM2) | 3-5, +3-5 for SAM | C / D | Caps are also growing regions. Cobweb mold is faint. Cannot find a patch nobody has prompted |
| 7 | Test-time / domain adaptation (AdaBN, TENT, colour normalisation) to rescue a public-photo model | **Unknown.** C: TENT ImageNet-C error 44.0 vs 49.9, but those are synthetic corruptions. A 13-method benchmark found it inconsistent on natural shift. AdaBN hurt in the rice DINOv2 study | A few hundred unlabelled frames | Nitro | 1-2 | C | Camera-to-camera is a natural shift, where the evidence says gains are small or negative |
| 8 | VOC/CO2/humidity sensors (SGP40/BME688 + SCD41 + T/RH, optional load cell) | **Unknown for mushrooms.** C: TGS e-nose detected liquid fungal cultures at about 3 h vs 72-120 h visible, with no accuracy reported. Species 4-class classification 70% (wheat) | Several full cycles of logs with event columns (mist, door, cleaning) and first-visible dates. At least 5 contamination events before any claim | ESP32 natively. Nitro for analysis | 1-2 build, then weeks of logging | C / D | Misting, door openings and ethanol cross-sensitivity. The SGP40 index re-baselines and may absorb a slow rise. Healthy mycelium also emits VOC/CO2 |
| 9 | Upgrading v2.2 (colour rules on grid cells) | **Measured, B, negative:** on Mendeley it flags 89% of healthy and 89% of mold photos (no separation). All 942 Zenodo test photos came out CANNOT_JUDGE. Time-lapse validation was synthetic only (18/18 green) | Real time-lapse with mold, which does not exist yet | ESP32-feasible logic, Nitro today | 2-3 | B (negative) / D | Colour does not separate white mold. About 40% of frames are PAUSED |

## 2. Ranked recommendation
1. **Lock the camera and build a healthy-only memory bank from his own frames (#1), restricted by time of day and gated by persistence (from #5).**
   - Use the existing `patchcore_proto.py` design, with a DINOv2-S variant (AnomalyDINO-style) as the second arm.
   - Keep one bank per lighting state. Mask the bed ROI with a hand-drawn static polygon (no learned segmenter yet).
   - Raise an alarm only when one patch area stays anomalous for at least 3 captures over at least 6 h.
   - Why first: it is the only option that can be built before any mold appears, the only one with a measurement on mushroom photos, and the code exists.
   - Expect a weak flag, not a diagnosis: in-domain bags gave 0.78, and a bank from another camera gave 0.38.
2. **Frozen-backbone few-shot classifier (#2), as soon as at least 15-20 labelled mold events exist.**
   - Score it on the same held-out days and beds as #1.
   - Evidence that labels from the target domain help: 10 per class beat every VLM (C). On Mendeley, supervised in-domain (0.893, TEST) beat healthy-only in-domain (0.78, VAL), though the splits differ, so this is indicative only.
   - If it wins, use #1 to propose frames and #2 to confirm them.
3. **VLM second-stage check (#4), only if #1 or #2 exceeds the false-alarm limit.**
   - Feed it only the flagged frames.
   - Accept it only if, on held-out data, it removes false alarms without rejecting any true event.
   - One day of work, but the evidence is weak and it is likely to call mycelium "mold".

**Do NOT build:**
- **#3 (fine-tuning C5):** it learned Zenodo-cabin shortcuts, and a frozen probe (#2) is cheaper with no worse evidence.
- **#7 (TTA/AdaBN rescue of public-photo models):** see the row above.
- **More public-dataset training of any kind:** the cross-camera negative control (0.38) and the v3 result (0.625) both say public photos do not transfer.
- **Zero-shot CLIP or a VLM as the primary detector.**
- **SAM2 growth tracking (#6) before any true-positive mold frame exists.**
- **More v2.2 colour-rule tuning (#9).**
- **Any claim about sensor lead time:** log #8 as context columns only (about 1 day of build), and claim nothing until 5 or more events exist.

## 3. Smallest real-photo set and collection protocol
**Camera (lock these before day 1 and write them in a settings file).**
- Rigid mount and fixed focus.
- Fixed resolution: at least 1280x960 if available, because early mold is small. Fixed JPEG quality.
- Auto exposure, auto white balance and auto gain OFF. Fixed exposure and gain values.
- Capture with the chamber LED on at a fixed level. Put a grey card in a corner of the frame.
- ESP32-CAM (OV2640): set aec/awb/agc off and record the values. If brightness still drifts by more than about 10% at the same hour, switch to a USB camera with v4l2 manual controls on the Nitro.
- Log timestamp, light state, misting events and door openings with every frame.

**Cadence.** One frame every 30 minutes (48 per day per camera).

**Healthy photos (enough for #1 and for counting false alarms).**
- At least 14 consecutive days, covering spawn run or colonisation through pinning to at least one harvest.
- At least 3 lighting states: LED on, ambient/off if used, and post-misting within 1 h.
- Bank: 200 frames drawn from days 1-10 only, about 20 per day spread across the hours and lighting states.
  - The prototype's numbers: 50 frames gave 0.70, 164 gave 0.78 and the curve was still rising. "200" is an extrapolation from that, grade D.
- Calibration: days 9-10 (about 96 frames). Used only to set the threshold.
- Hold-out: days 11-14, every frame (about 190 per bed), never seen by the model.
- If there are 2 or more beds/bags in view or in separate chambers, also hold out one whole bed for all days.

**Mold and disease photos.**
- Count independent EVENTS (one bed/bag patch = one event), not frames. All frames of one event share one cluster key.
- Minimum for the main claim: 20 events (any class). If all 20 are detected, the one-sided 95% lower bound on recall is about 0.86. With 10 of 10 it is about 0.74.
- Minimum per class for any per-class statement: 10 events per class. Below 10, report "per-class not testable".
- Hold out at least half of the events, split by event and by day, for the test. Never split frames from one event across train and test.
- If natural mold is rare: photograph a sacrificial contaminated bag in a separate box, OUTSIDE the chamber (spores spread), with the same camera model and locked settings. Report these as "staged, other enclosure", separately from natural events.

**Labelling.**
- One label per bed ROI per frame: healthy / green mold / cobweb / other disease / pins-fruiting / uncertain.
- Record the "first human-visible" frame for each event.
- Label in a pass that cannot see any model score. Re-label 10% a week later and report the agreement.
- Exclude "uncertain" frames and count them. Pins-fruiting count as healthy for scoring, but are reported as their own false-alarm category.

**Pass rule (write it to `PASS-RULE.md` and commit its sha256 BEFORE any hold-out frame is scored).**
- Threshold: fixed on calibration days so that, after the persistence rule, at most 1 alarm episode per bed per day occurs.
- Alarm episode: consecutive flagged captures of one bed. A new episode starts only after 6 h clear.
- **False alarms per bed-day on hold-out healthy days at most 0.5.** Also report the exact Poisson 95% upper bound. With 4 days x 1 bed the bound is wide; state it.
- **Event recall at least 0.80**, counting an event as detected if an alarm fires within 48 h after its first human-visible frame. Also report the one-sided 95% lower bound.
- Report median detection delay (h), cluster-bootstrap AUC (not a gate), and the same metrics for v2.2 and a trivial mean-colour-change baseline on the same frames.
- The method must beat both baselines. Score once. Any rerun is logged as a deviation in the style of DEVIATIONS.md.

## 4. Still unknown, and the cheapest experiment for each
| Unknown | Cheapest experiment |
|---|---|
| False alarms per day on his chamber from growth, misting and lights (the decisive unknown; needs NO mold) | 7 days of locked-camera healthy frames. Bank from days 1-4, count episodes on days 5-7. About 1 h of Nitro work after collection |
| Can early white mold be seen at his camera's resolution and distance at all? | Photograph one known-contaminated bag outside the chamber at the same distance and settings. A human tries to mark it blind |
| Does DINOv2 (AnomalyDINO-style) beat the ResNet50 bank? | Add a DINOv2-S arm to `patchcore_proto.py` on Mendeley TRAIN/VAL only (half a day; TEST stays locked) |
| Does a frozen-backbone few-shot probe with 15+15 or 50+50 labels beat healthy-only? | Logistic regression on DINOv2/OpenCLIP embeddings of Mendeley TRAIN subsets, scored on VAL (half a day) |
| Is the prototype's 0.78 inflated by same-bag leakage (DEVIATIONS item 1)? | Re-run with Mendeley VAL clusters merged by dHash within 2 or adjacent file numbers |
| Does a VLM remove false alarms without dropping true events? | Feed the false-alarm episodes from row 1 and any staged positives to gemma3:4b, temperature 0, twice each |
| Do cheap gas sensors give any lead time in his chamber? | One SGP40 + SCD41 logger plus an intake reference sensor, logging during the same weeks. Compare with the first-visible labels. No claim before 5 events |
| Does the ESP32-CAM hold locked exposure? | 24 h of captures. Compare grey-card mean brightness at the same hour across days |

## 5. Claims re-checked and downgraded
**Re-checked and they held (URL opened this session):**
- AnomalyDINO one-shot MVTec 93.1 to 96.6 (arxiv 2405.14529).
- WinCLIP 91.8/85.1, 78.1/79.6, 93.1/95.2, 83.8/96.4 (2303.14814).
- PatchCore drift 71.9 to 70.3, 91.6 to 74.4, PG2 40.9 to 14.2, and contamination 89.2 to 84.7 (2503.23451).
  - The 0% baseline label is the paper's table layout; the paper does not state it.
- VLM 54.9% / 35.6% vs YOLO11 77.3% with 10 images per class, 372 datasets (2512.15977).
- CLIP zero-shot 8.42 / 35.84 / 25.94 and 16-shot PlantDoc 41.19 / 57.03 / 58.61 (2408.03120).
- Gemma 75.2 to 86.8, MiniCPM 63.0 to 68.3, F1 0.46 (2605.27595).
  - The few-shot setting used one image per category (healthy plus diseased). The tomato set size is not stated.
- E-nose about 3 h vs 72-120 h visible, no accuracy reported (PMC6456197).
- MoldVision AUC 92.7 and F1 38.8 vs 92.1, 161 isolates (Dryad).

**Downgraded:**
- **Prototype: "0.78 is above the failed 0.625".** This is apples to oranges.
  - 0.625 was a cross-domain TEST score. 0.78 is in-domain VAL with an in-domain bank.
  - The fair in-domain comparison is supervised variant B at 0.893 (TEST, different split). So healthy-only was *weaker* than supervised when labels from the target domain exist.
  - Its advantage is needing no mold labels to build, not accuracy.
- **Prototype: "ZEN cluster_key equals the file path, so cluster = photo".** results.json shows 482 photos in 411 clusters, so the statement is false. The conclusion (AUC about 0.995) does not change.
- **Prototype: "greedy beat random coreset".** Weakly supported.
  - Paired by seed (same subsets), greedy was higher in 7 of 7 Mendeley pairs, by 0.02-0.06 on the means.
  - But each gap is far inside the CIs (about plus or minus 0.11), the choice was made on the same VAL, and it rests on one backbone and one coreset fraction.
  - Read it as "slightly higher here", not established.
- **Prototype: 0.78 Mendeley AUC.** Possibly inflated. DEVIATIONS item 1 says same-bag Mendeley leakage across splits is probable, and near-duplicate healthy VAL photos would sit close to the bank.
- **Prototype: "150-200+ photos gives about 0.78 or better".** This is one curve from a single run at 164 photos, so it is extrapolation (D).
- **Prototype: TEST isolation and CI method.** Verified sound in the code:
  - The rows are filtered to TRAIN/VAL on load, `feat()` asserts the split before opening any image, and TEST paths exist only as manifest text.
  - The CI is a percentile bootstrap over clusters (2000 resamples, single-class resamples skipped; cluster label = any non-healthy). That is standard. With Mendeley at 112 photos in 109 clusters it is close to photo-level.
- **R1 grades PatchCore "A for MVTec".** That conflicts with R1's own definition (A = relevant data). Here it is C.
- **Snippet-only numbers kept out of the table:**
  - PatchCore 99.1 vs PaDiM 97.9.
  - MVTec AD 2 AU-PRO 92.7 to 53.8.
  - PatchCore few-shot 83.4 / 95.4 / 97.5.
  - Thai Sajor-caju 94.35% precision.
  - DINOv2 rice F1 0.721 / 0.451.
  - Gemini-3 about 62%.
  - The GPT-5 soybean anecdote.
- **AnomalyDINO VisA 87.4 to 94.8 and LeafBench GPT-4o 92.5:** R1/R2 opened these, I did not re-check them.
- **R3 vs R4 disagree on whether the Penn State green-mold page was opened.** Its content is treated as C at best.
