# Independent review of 00-protocol/PASS-CRITERIA.md (v3), 2026-12-18

Reviewer: Opus subagent, adversarial. Read only text/CSV files; no images opened, no model run, nothing downloaded.

## Evidence (from specimen_groups.csv and the authors' results/threshold_and_leakage_checks.json)
- ab009 (white): 3,195 photos, 2,729 specimen ids, no specimen id spans two classes. Per class (photos / specimens / singletons): healthy 731/557/428, bb 576/557/538, cw 664/559/460, db 665/605/554, wb 559/451/371. Largest group: 5 photos.
- Expected TEST specimen clusters at 30 %: about 167 healthy, 167 bb, 168 cw, 182 db, 135 wb (before dHash merging). P1 (>= 5 per class, >= 10 healthy/diseased) is therefore trivially met. It is not a real check.
- How the authors made the groups (match_specimens.py): mutual best match only, **within the same class**, using 48 px grey high-pass/gradient similarity > 0.97. That measure does not handle rotation or flips, and it never compares photos across classes. The authors' own check found 3 cross-class matches in the 0.97-0.989 band, and a 5-6 point "seen specimen" accuracy gain that persists below 0.97. Under-grouping is therefore documented.
- P4 power (exact binomial, gate = point recall >= 0.80): with n = 135 a true recall of 0.75 passes 10 % of the time and 0.85 passes 96 %. With n = 167 the figures are 7 % and 96 %. The gate is meaningful at these counts. All four classes pass together about 86 % of the time if the true recall is 0.85.

## Findings

**C1 (Critical): VAL threshold may be in-sample.** Section 5 says the chosen config is "trained once" but does not say on what. If that run trains on TRAIN+VAL, the VAL scores used for the P3 and X3 threshold are training-set scores. Fix: train the final model on TRAIN only and set the threshold on VAL. Or set the threshold on out-of-fold CV scores. State which.

**H1 (High): specimen under-grouping leaks near-duplicates.** The grouping cannot see rotated or flipped re-shots, or cross-class copies. Fix: (a) keep the authors' global specimen_id, which also links white photos through UV twins. (b) Add sha256 plus dHash over all 8 rotation/flip variants, compared across classes and across splits. (c) Exact or near duplicates across classes count as label noise: drop all copies and list them. (d) After the split, report how close each TEST photo's nearest TRAIN photo is, using a generic frozen ImageNet embedding (no labels). Also report results with TEST clusters that have a TRAIN neighbour above a pre-declared similarity removed.

**H2 (High): transitive dHash merging can collapse.** Photos of centred specimens against the same cabin background may chain through Hamming <= 8 into one giant cluster, and that cluster may mix classes and then be "dropped". Fix: declare now that if the largest cluster is over 2 % of its class, or over 2 % of photos are dropped, the dHash merge is skipped and only specimen_id plus exact/rotated duplicates are used. Make P1 report the cluster-size distribution and the number of dropped photos.

**H3 (High): Variant B's D-MEND line is not cross-domain.** B trains on 70 % of the same bags, camera and farm. Fix: call it "D-MEND seen-domain (Variant B)". Only Variant A may support "works on a new species, camera, farm". The headline must also not combine A and B, for example by quoting B whenever A fails.

**H4 (High): D-MEND same-bag leakage (Variant B).** The same bag may be photographed on different days, from different angles, or at different infection stages, possibly in different class folders. iPhone EXIF may also be stripped. A 10-minute rule plus Hamming <= 10 will miss these. Fix: add the rotation/flip hash and the embedding nearest-neighbour check for D-MEND. Specify whether the hash split is stratified by the 3 folders or by the binary label. Pre-declare X3's fallback when D-MEND VAL has fewer than 20 healthy clusters, because a 5 % false-alarm limit on a few clusters then means "zero false alarms" and gives an unstable threshold.

**H5 (High): pretrained weights could contain the test data.** "HF / timm weights" could include checkpoints fine-tuned on this Zenodo set (e.g. Albayrak et al.'s ViT/ResNet) or on Mendeley. Fix: allow only generic weights (ImageNet / self-supervised web weights). Record the source and the sha256 of the weight file.

**M1 (Medium): forking paths.** The 8 candidates are acceptable, but the protocol also needs: full hyperparameters and one fixed seed per candidate (no seed re-runs); early stopping only on VAL; the CV fold assignment fixed by the same hash; and CANDIDATES.md, make_splits.py and score_locked.py hashed and committed before the first training run. "Once per output folder" must also say that a new output folder is a protocol violation, as in the old protocol, section 6.3.

**M2 (Medium): verdict ambiguity.** "INCONCLUSIVE for the missing part" lets a PASS be quoted while P4 is incomplete. Fix: any INCONCLUSIVE sub-gate means the line cannot be PASS. Also say how T2 picks a class: argmax of the cluster-mean probabilities.

**M3 (Medium): source shortcut.** In training, D-HF is all mold and M18K is all healthy, so the dataset of origin predicts the label. Fix: report per-source score distributions, and state that S1 and S2 are weakened by this.

**M4 (Medium): S1 needs both classes.** AUC is undefined without no-mold clusters, and D-HF has about 28 scenes, so about 8 in TEST. Fix: require >= 5 clusters of each class, else INCONCLUSIVE.

**L1 (Low): cluster score definition.** Mean vs max hardly matters on D-ZEN, where most clusters are single photos. On D-MEND the mean dilutes small lesions. Keep the mean as the gate and report max as a sensitivity check.

**L2 (Low): P2 and P1 are easy in-domain.** Published in-domain accuracy on this set is about 99 %. A PASS there is expected and says little about the chamber. The headline wording should read "new photos not matched to any training specimen, same cabin and farms", not "new specimens".

## Conflicts Amendment 2 must resolve
1. Old section 2 and section 6.5 treat U1 as wholly untouched, to be used once per frozen version. Amendment 2 must say that U1 is now split 30/70, and that Variants A and B each count as a frozen version.
2. The v2.2 comparison is "no gate" here, but the old protocol gates v2.2 on U1 with criteria 1-5. State whether the old U1 verdict is computed on the whole U1 or only on D-MEND TEST. It must be computed before any v3 training touches D-MEND TRAIN, or Variant B's use of those images must be stated as having no effect on v2.2.
3. The old protocol requires the class mapping to be fixed by Marven or the supervisor. Here the lead fixed it. Record who fixed it.
4. Old Amendment 1, item 6 requires a push or the hash sent to the supervisor before scoring. Here "no push" makes the timestamp self-asserted. Require the commit hash to be emailed to the supervisor before the first scoring.
5. Keep the old rule that the zip must pass `unzip -t`.

## Missing for reproducibility
Record: sha256 of the dataset archives; per-file sha256 manifests; the dropped and duplicate lists; a flow table (photos to clusters to splits); environment lock; GPU determinism flags; all 8 candidates' CV results; weight-file hashes; threshold values; and the run log of score_locked.py.

## Verdict
Do not freeze as is. It is safe to freeze and commit after C1, H1-H5 and M1-M2 are written into the file and Amendment 2 covers conflicts 1-4. The other items can be stated as known limits.
