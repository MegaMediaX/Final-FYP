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
Commit id of this protocol: ______ (filled by lead). Commit time: ______.

## 7. Known limits that remain
No physical chamber and no human labels exist today (see remaining-human-items.md). U1 is from other farms/cameras (domain shift); U2 does not exist yet. The M18K sample is a development/evaluation set (single farm, healthy only) and is NOT untouched.
