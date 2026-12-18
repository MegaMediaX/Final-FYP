# Photo check: protocol written BEFORE any scoring (2026-12-18)
Hashes of the rules, harness and the frozen CAM1 config at that moment: `PRE-REGISTRATION-hashes.txt`.

Rules (code `03-code/molddet2/photocheck.py`, thresholds `photocheck.yaml`): resize to 640x480; quality gates -> CANNOT_JUDGE
(too_dark, overexposed, blurry, colour_cast, too_few_valid, green_dominated measured before white balance);
grey-world white balance (gains capped); per-pixel green/teal rule of molddet2 (hue 80-200, plus s <= 0.60 to drop vivid objects),
brown/black patches = pixels < 0.45 x local mean luma, classified by hue/saturation; regions kept by area; white anomaly = WATCH note only.
Decision on flagged area share of the valid image: >= suspect_frac SUSPECT; < normal_frac (= 0.25 x suspect_frac) NORMAL;
in between CANNOT_JUDGE (borderline_evidence). No hard alarm exists in this mode.

Data and splits: HF Trichoderma, by scene (dup_group), dev if sha256("photocheck-v1|"+scene)[0] is even; all non-excluded photos used.
M18K sample (150 files evenly spaced over Growth.zip, sorted by name): blocks of 15 alternate dev/held-out. M18K labelled "healthy" by assumption only.

Tuning (dev only): grid s_min {0.08,0.10,0.15} x suspect_frac {0.005,0.01,0.015,0.03} x dark policy {suspect,watch} x dark min area {0.04,0.08}.
Feasible = dev false-SUSPECT <= 5 % on healthy M18K AND <= 15 % on HF no_mold. Best = highest mean per-scene recall on dev green-mold scenes,
then fewest CANNOT_JUDGE on healthy dev photos, then larger suspect_frac. If nothing is feasible nothing is frozen and that is reported as a failure.
Then the config is frozen (`03-code/configs/photocheck-v1.yaml`, sha256 in `FROZEN.txt`) and held-out is scored once (script refuses a second run).
Comparison: the old molddet2 single-photo green rule (`hf_check.py`), computed on the same photos.
