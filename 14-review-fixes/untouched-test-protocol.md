# Untouched test protocol for the mold photo check (review items H1, H2)

Written 2026-12-18 BEFORE any untouched data has been opened or scored. Status: DRAFT until the lead commits this file and the hash list to git; scoring is not allowed before that commit exists (the commit id and time are the external timestamp).

## 1. Why
The HF held-out scenes were seen during rule design (leakage H1) and the earlier pre-registration was neither git-timestamped nor able to fail on recall (H2). This protocol fixes both: untouched sets, fixed thresholds, explicit FAIL, hashes recorded, commit before scoring.

## 2. Untouched sets (neither has been used for design, tuning or labels)
- **U1: Mendeley mushroom-disease set** (DOI 10.17632/jrbx34k77g.2, CC BY 4.0 as recorded; licence to be re-verified). Usable only once Marven provides a complete zip that passes `unzip -t`. The current 207 MB partial file is NOT usable and has not been opened for content. Labels = the dataset's own class folders/names (not AI labels). Mapping of classes to mold/no_mold is fixed from the dataset's published class list BEFORE opening the images, by Marven or the supervisor, and written into the manifest file; classes that are not clearly "green mold/Trichoderma" or "healthy" are left out, not forced.
- **U2: real chamber photos** from the project's ESP32-CAM(s), with and without mold, ideally with the reference card. Collected by Ameer/Marven; labelled by a human (not AI), blind to the detector output, ideally two raters with Cohen's kappa. Never introduce mold on purpose (design-v2 8.4).
Neither set may be viewed through the detector, or used for any threshold decision, before the commit in section 6.

## 3. Unit of analysis (cluster)
Clusters are scenes/beds/sessions, never photos. U1: images whose 64-bit dHash Hamming distance is <= 10, or with the same source subfolder and capture time within 10 minutes, form one cluster; build the clusters from file data only (no detector). U2: one cluster per bed per day. All CIs are scene-cluster bootstrap (4000 resamples, seed 20261218) or exact scene-level; photo-level intervals are not reported as headlines.

## 4. Frozen items (hashes recorded 2026-12-18; scoring aborts if any differs)
| Item | sha256 |
|---|---|
| 03-code/configs/photocheck-v1.yaml | 584ccbf76931177933a25e7285cc3e383cf5c36b1e611dfd618d0b6fe0367393 |
| 03-code/configs/tuned-cam1.yaml | bd4647bb71204afdbd8131e875151a5ab9cef037b26cc97f4a1bff6e1f5d2a0d |
| 03-code/molddet2/photocheck.py | cd25bbc04c2e9c94e9b652461cc518b635cfe80c4fa43f83e3d2687e3a507756 |
| 03-code/molddet2/photocheck.yaml | 6afe293c214b170f0795226c22dd739f5dd2907c004784c27dd639ef851e8647 |
| 03-code/photocheck_eval.py | c19526dfc043ea515bdccd20c7505c9ce50ef1c7672740094c8edc83d912b7e5 |
| 14-review-fixes/analysis/untouched_score.py (scorer, thresholds inside) | 85ea127db814e95b0fc0643452d01e100bb17a2e40e7da247d89964b7f61eedb |
Venv versions: `07-mold-detection/03-code/requirements.lock`.

## 5. Acceptance criteria, fixed now (all must hold; any miss = FAIL)
Applies to the frozen photo check as is, no retuning, on each set separately (U1 and U2 are never pooled).
1. Enough data: at least 10 mold clusters and at least 10 no-mold clusters. Fewer = INCONCLUSIVE, which is reported as "not validated" (not as a pass).
2. **Minimum recall:** at least 70 % of mold clusters have at least one SUSPECT photo (scene recall >= 0.70).
3. **Maximum false-SUSPECT per scene:** at most 10 % of no-mold clusters have any SUSPECT photo, and photo-level false-SUSPECT on no-mold is at most 5 %.
4. **Discrimination:** AUC of the flagged-area score (mold vs no-mold) with the lower end of the scene-cluster bootstrap 95 % interval above 0.50.
5. CANNOT_JUDGE on at most 30 % of all photos (a detector that abstains on most photos is not useful).
For reference: on the HF held-out scenes the frozen check had scene recall 3/8 (37.5 %), no-mold scene false-SUSPECT 3/11 (27 %), AUC 0.60 [0.48, 0.69]: it would FAIL criteria 2, 3 and 4. Expect a FAIL on real data unless the method changes; that is a legitimate result and is reported as FAIL.

## 6. Procedure and timestamp
1. Lead commits this protocol, `untouched_score.py` and the hash table to git (commit id recorded below). No scoring before this.
2. Build `MANIFEST.csv` (file, cls, cluster, source) from the dataset's own labels (U1) or human labels (U2), without running the detector.
3. Run once: `07-mold-detection/03-code/.venv/bin/python 14-review-fixes/analysis/untouched_score.py MANIFEST.csv OUT_DIR` (it checks hashes, refuses a second run in the same OUT_DIR; a different OUT_DIR is a protocol violation unless the first run crashed before writing result.json, and must then be explained).
4. Report `result.json` and `per-photo.csv` unedited, with the verdict, in the report. A FAIL is not re-run after a code or config change; any later change creates a NEW protocol and a NEW untouched set (U1/U2 are then burned).
5. If the detector changes (new thresholds, white-balance card), it needs a new, never-seen set; U1 and U2 may be used only once per frozen version.
Commit id of this protocol: `fb17042066c88240184640b360a9fb703974705b` (committed 2026-12-18T13:27:09+02:00). Amendment 1 and the scorer change: `a998b2d`. Both were pushed to `MegaMediaX/Final-FYP` main on 2026-12-18 (`fe0374d..a998b2d`), so GitHub's push record is the external timestamp for the amendment; `fb17042` was authored locally before that push.

## 7. Known limits that remain
No physical chamber and no human labels exist today (see remaining-human-items.md). U1 is from other farms/cameras (domain shift); U2 does not exist yet. The M18K sample is a development/evaluation set (single farm, healthy only) and is NOT untouched.

---

## AMENDMENT 1, dated 2026-12-18 (written after the original commit `fb17042`, before any untouched data was opened or scored)
Reason: the examiner's re-review (12-academic-review/review-2.md, N1 and N2) found that section 2 cannot be applied to U1 as written. The original text above is kept unchanged; where this amendment differs, the amendment governs. No MANIFEST.csv, result.json or untouched image exists at the time of writing, and the scorer has never been run on untouched data.

1. **What U1 really contains.** The Mendeley set (DOI 10.17632/jrbx34k77g.2, checked against the DataCite record on 2026-12-18) has three classes: healthy (299 images), single-infected (147) and mixed-infected (315), 761 in all. Infection means green mold, black mold, or a combination. No class is "green mold only". The images are mushroom cultivation bags photographed with an iPhone 11 Pro Max in Savar, Dhaka, Bangladesh, probably not Agaricus bisporus (species not stated in the record).
2. **Class mapping, fixed now.** mold = any infected class (single-infected and mixed-infected); no_mold = healthy. The unit is the scene cluster of section 3, so the mapping is applied at scene level: a cluster is a mold cluster if its images come from infected-class folders, and a no-mold cluster if from the healthy folder. A cluster that mixes classes is left out and listed in the manifest. This is a pooled mold label (green and black); the frozen check treats black mold as WATCH, so a low recall on black mold is expected and is reported, not excused.
3. **A U1 result is NOT evidence for Agaricus.** U1 can only say whether the frozen check discriminates on another species, camera and farm. A PASS on U1 would not show that the check works on Agaricus beds in the project box; a FAIL would count against the check as a general method. Neither is a validation for the project. U2 (real chamber photos, human labels) is still needed for that.
4. **INCONCLUSIVE by construction if the mapping gives no mold clusters.** If the mapping above yields fewer than 10 mold clusters or fewer than 10 no-mold clusters (including zero mold clusters), the verdict is INCONCLUSIVE (not validated), never PASS and never FAIL, as criterion 1 already says.
5. **Scorer aligned with the protocol.** `analysis/untouched_score.py` previously returned FAIL when criterion 1 was not met (with zero mold clusters the recall is undefined and compared as FAIL). It now returns INCONCLUSIVE in that case and PASS or FAIL otherwise. Only the verdict assignment changed; thresholds, hash checks and statistics are as before. Checked in a scratch folder on one synthetic no-mold image (verdict INCONCLUSIVE, no write to the project). New scorer hash:

| Item | sha256 |
|---|---|
| 14-review-fixes/analysis/untouched_score.py (scorer, AMENDED 2026-12-18; supersedes the 85ea127d... row in section 4) | 0dd8e61fd14a952114ace4b30a319bb04a344d6134fd7cd123ad3842c8e8373d |

The five frozen detector files and configs in section 4 are unchanged (hashes re-checked, see CHANGELOG).
6. **Timestamp caveat.** The commit of this protocol (`fb17042`) and any commit of this amendment exist only in the local repository: they have not been pushed (`main` was ahead of `origin/main`), so the commit time is self-asserted and could be rewritten until the commit is pushed or its hash is sent to the supervisor. The commit id and time fields in section 6 were filled after the push (see section 6). Scoring must wait until the amendment is committed and pushed (or its hash sent to the supervisor) and the section 6 fields are filled.
7. The protocol and this amendment were written by the same AI lead session that wrote the scorer. This is acceptable only because no untouched data has been reachable.

---

## AMENDMENT 2, dated 2026-12-18 (written before any Mendeley image was opened, hashed or scored, and before any v3 model was trained)
Reason: Marven asked for a learned detector (v3) and a better test; a large public Agaricus disease set with dataset-native labels was found (Zenodo 20260929). The original text and Amendment 1 are kept unchanged; where this amendment differs, it governs.
1. **v3 has its own protocol**: `15-mold-v3/00-protocol/PASS-CRITERIA.md` (pre-registered separately, committed before any image is opened). It governs the v3 learned model only. This file keeps governing the frozen v2.2 photo check.
2. **U1 (Mendeley) is partitioned, before opening, by a deterministic hash rule** (v3 criteria section 4): 30 % of scene clusters form **MEND-TEST** (locked), 70 % **MEND-DEV** (released for v3 Variant B training and validation). The frozen v2.2 photo check is scored once, on MEND-TEST only. The earlier wording "whole U1 untouched" is narrowed to MEND-TEST. Reason: without any Mendeley green-mold training data, v3 has only the 28-scene HF set to learn green mold from.
3. **U2 (real chamber photos) is unchanged**: still needed, still not available; no v3 result substitutes for it.
4. **Timestamp caveat unchanged and stronger**: nothing is pushed in this job, so the commit time of this amendment and of PASS-CRITERIA.md is self-asserted. The v2.2 scoring on MEND-TEST waits until the v3 criteria are committed (it is run together with v3 final scoring, not before).
5. The amendment was drafted by the same AI lead session; an independent Opus review of the v3 criteria precedes opening any image.

6. **Resolutions added after the independent Opus review of the v3 criteria (same date, still before any image was opened).** (a) U1 is split 30 % MEND-TEST / 70 % MEND-DEV by a hash rule stratified by the three class folders; Variants A and B of v3 and the frozen v2.2 check each count as a separate frozen version, each scored once on MEND-TEST. (b) The v2.2 verdict on U1 is computed on MEND-TEST only, with the old criteria 1-5, and it is computed in the same scoring session as v3 and not gated by v3; Variant B's use of MEND-DEV has no effect on v2.2 because v2.2 never trains. (c) The class mapping (mold = single- or mixed-infected, healthy = healthy) was fixed by the AI lead (not by Marven or the supervisor) in Amendment 1 and is restated unchanged; Marven may overrule it only before scoring. (d) Nothing is pushed or sent in this job, so item 6 of Amendment 1 cannot be met: every U1 result will be labelled "timestamp self-asserted, not externally anchored". (e) The old rule that the zip must pass `unzip -t` stays.
