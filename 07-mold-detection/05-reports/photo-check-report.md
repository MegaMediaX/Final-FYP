# Photo check: one picture, three answers (NORMAL / SUSPECT / CANNOT_JUDGE)
Date 2026-12-18. Code `03-code/molddet2/photocheck.py` (+ `photocheck.yaml`), harness `03-code/photocheck_eval.py`, results `04-tests-and-results/photocheck/`.
Usage: `cd 03-code; .venv/bin/python -m molddet2.photocheck PHOTO.jpg --out OUT --config configs/photocheck-v1.yaml`.

## Bottom line
The mode works mechanically (it never raises an alarm, outlines suspect regions, says CANNOT_JUDGE on bad photos), and it is far
more specific than the old single-photo green rule. But **as frozen it finds almost none of the mold in the public mold photos**
(2 of 57 green-mold photos flagged SUSPECT on held-out scenes). The two goals pulled against each other on these data and the
pre-registered tuning rule chose specificity. Do not present this as a working mold detector; it is a prototype with a measured, poor recall.

## What it does
Resize to 640x480; quality gates (too dark, overexposed, blurry, colour cast, too few valid cells, scene dominated by green before
white balance) -> CANNOT_JUDGE. Else grey-world white balance (reused `pixels.py`), the molddet2 per-pixel green/teal rule (plus a vivid-object
cut), brown/black patches darker than their surroundings, area filters. Flagged area >= suspect_frac of the valid image: SUSPECT; below
a quarter of that: NORMAL; in between: CANNOT_JUDGE (borderline_evidence). White anomaly (pale fuzzy cells) is a WATCH note only and never changes the status.
Frozen values: `configs/photocheck-v1.yaml`, sha256 `584ccbf76931177933a25e7285cc3e383cf5c36b1e611dfd618d0b6fe0367393` (s_min 0.15, suspect_frac 0.015,
dark patches WATCH-only, dark min area 0.04). `configs/tuned-cam1.yaml` and molddet2 behaviour are untouched (hash check in `PRE-REGISTRATION-hashes.txt`).

## Data (see 01-sample-data/downloads/DOWNLOADS.md)
- Mold: HF Trichoderma, 291 JPG, 28 scenes, **AI-made labels** (excluded photos dropped: 114+126 = 240 used). Split by scene.
- Healthy: M18K Growth subset, public DigitalOcean link from the repo README, no account needed. 150 photos (76 MB) sampled evenly. "Healthy" is an assumption, not checked photo by photo. Photos are from a farm camera with harsh light, not the chamber camera. Dev = blocks 0,2,.. of 15 consecutive files (75), held-out = odd blocks (75). Neighbouring shots of one bed are in the same block, but the held-out photos still come from the same beds as dev ones over time, so the healthy result is less independent than it looks.

## Protocol (written before scoring: `PROTOCOL.md`)
Rules and thresholds fixed first; tuning only on the dev split (48 settings, objective in the protocol); config frozen and hashed; held-out scored once (script refuses a second run).

## Results, HELD-OUT (scored once, frozen config)
| Set | n | NORMAL | SUSPECT | CANNOT_JUDGE |
|---|---|---|---|---|
| **Healthy Agaricus (M18K)** | 75 | 75 | **0** (false-SUSPECT 0.0 %, exact 95 % CI 0.0 to 4.8 %) | 0 (0 %, CI 0 to 4.8 %) |
| HF no-mold photos (oyster, AI labels) | 40 | 33 | 4 (10.0 %, CI 2.8 to 23.7 %) | 3 (7.5 %) |
| HF mold, green (AI labels) | 57 | 40 | **2 (recall 3.5 %, CI 0.4 to 12.1 %)** | 15 (26 %) |
| HF mold, dark/black (AI labels) | 17 | 7 | 4 (23.5 %, CI 6.8 to 49.9 %) | 6 (35 %) |

Recall by scene (held-out green-mold scenes, SUSPECT / photos): G003 0/5, G004 0/4, G007 2/22, G009 0/11, G013 0/14, G019 0/1: **1 of 6 scenes has any hit**, mean scene recall 1.5 %.
Dark-mold scenes: G024 1/1, G025 3/16. Photo-level CIs ignore that photos of one scene are not independent, so they are too narrow; scene level (6 scenes) is the honest unit and is tiny.

DEV (used for tuning, so optimistic; reference only): healthy 0/75 SUSPECT; HF no-mold 5/40 (12.5 %); green-mold 4/86 (4.7 %), scene recall 1/7 scenes (G005 4/34).

## Comparison with the old single-photo green rule (`hf_check.py`, same photos)
| Set | old rule fires | new photo check SUSPECT |
|---|---|---|
| Healthy M18K held-out | 49/75 = 65 % (CI 53.5 to 76.0 %) | 0/75 |
| Healthy M18K dev | 62/75 = 83 % | 0/75 |
| HF no-mold held-out | 24/40 = 60 % (CI 43.3 to 75.1 %) | 4/40 |
| HF green mold held-out | 52/57 = 91 % | 2/57 |
(Earlier figure 9/16 no-mold: one-per-scene photos; here all photos.) The old rule is not usable on single photos: it fires on most healthy beds. The new rule trades nearly all of its recall for specificity.

## What failed and why
1. Brown/black "darker than surroundings" patches fired on 81 to 83 % of healthy M18K dev photos (dark casing between white mushrooms), at every threshold tried. Tuning therefore demoted them to WATCH-only, which also removes most dark-mold detection (G025 mostly missed).
2. Green mold in the HF bags is sparse, dull grey-green fuzz on straw/white mycelium. Any setting that keeps healthy false-SUSPECT low also drops recall to near zero: on dev the best feasible setting had 1.7 % scene recall; settings with 50 to 98 % recall had 40 to 90 % false-SUSPECT on HF no-mold and 5 to 83 % on healthy.
3. Grey-world white balance on a bed that is mostly brown shifts hues (green patches can read as teal) and cannot be trusted without a reference card.
4. 26 % of green-mold photos end as CANNOT_JUDGE (borderline evidence): the mode does say "not sure" on many mold photos instead of missing them silently, but that is no help for catching mold.

## Limits (be honest in the thesis)
- Other cameras and lighting (phone bags, farm camera with harsh light); thresholds are still guesses for the real chamber camera.
- Mold labels are AI-made (about 13 % of first-pass "no/unsure" were actually mold); healthy labels are an assumption. Results are an upper bound for recall and not a proof of specificity.
- Only 6 held-out mold scenes; healthy photos are from one farm and a few beds.
- Oyster mushrooms in plastic bags are not Agaricus in a chamber; M18K shows the right species but no mold, so recall on Agaricus mold is unmeasured.
- A real test needs chamber photos with the real camera, with and without mold, ideally with the reference card; thresholds should then be re-tuned.

## Suggested next step
Keep the mode as a "look here" helper for green/teal patches, use WATCH-only for dark patches, and collect real chamber photos. Do not rely on a single photo for mold; the time-series detector with the card remains the main design.

## Tests
`tests/test_photocheck.py` (27) and `tests/test_photocheck_eval.py` (7): coverage of `molddet2/photocheck.py` 96 %, `photocheck_eval.py` 69 % (CLI tune/score paths run for real, not unit-tested). Whole suite: 338 passed (304 old + 34 new).
Examples (annotated, 640 px): `04-tests-and-results/photocheck/examples/`. Per-photo results: `per-photo-held.csv`, `per-photo-dev.csv`; numbers: `held-out-summary.json`; tuning grid: `tuning-dev.json`.
