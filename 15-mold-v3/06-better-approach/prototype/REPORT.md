# PatchCore-style healthy-only detector: prototype report

Script: `patchcore_proto.py`; raw output: `run.log`, `results.json`. Run with the project venv, `-I`.

## Setup
- Backbone `resnet50.a1_in1k` (timm, cached; wide_resnet50 not cached). Layers 2+3, 3x3 local average pooling, layer3 upsampled and concatenated (1536 ch), reduced to 512 by adaptive channel pooling. Image resized to 256x256, giving 32x32 = 1024 patches per photo.
- Memory bank: healthy TRAIN photos only, coreset fraction 10% (greedy k-center on a 128-d random projection, or random subsampling). Score = max over patches of nearest-neighbour L2 distance to the bank. Positive class = anything not healthy.
- Eval on VAL only. The code filters split.csv to TRAIN/VAL on load (TEST rows are never kept) and asserts split membership before every image open. TEST was never read, listed or scored.
- Cluster-level AUC = mean photo score per cluster_key. 95% CI = bootstrap over clusters, 2000 resamples, seed 20261218. Photo-level AUC also given.
- Subsets of 20/50 healthy photos were drawn at 3 seeds (mean shown, std in table). "All" = every TRAIN healthy photo (one run). Greedy vs random coreset was compared on VAL (the only choice made on VAL, among those two options). Nothing else was tuned.

## Results (VAL)
| Exp | Bank photos | Coreset | Cluster AUC (mean over seeds, +-sd) | Mean bootstrap 95% CI | Photo AUC |
|---|---|---|---|---|---|
| 1 MEND->MEND (109 clusters: 44 healthy, 65 mold) | 20 | greedy | 0.623 +-0.000 | 0.51-0.73 | 0.629 |
| | 20 | random | 0.589 +-0.009 | 0.47-0.70 | 0.593 |
| | 50 | greedy | 0.704 +-0.038 | 0.60-0.80 | 0.709 |
| | 50 | random | 0.646 +-0.036 | 0.54-0.75 | 0.651 |
| | 164 (all) | greedy | 0.781 | 0.69-0.87 | 0.786 |
| | 164 (all) | random | 0.764 | 0.66-0.85 | 0.769 |
| 2 ZEN->ZEN (411 clusters: 84 healthy, 327 diseased) | 20 | greedy | 0.995 +-0.001 | 0.990-0.999 | 0.996 |
| | 20 | random | 0.994 +-0.002 | 0.988-0.998 | 0.995 |
| | 50 | greedy | 0.996 +-0.001 | 0.993-0.999 | 0.997 |
| | 50 | random | 0.995 +-0.001 | 0.990-0.999 | 0.996 |
| | 410 (all) | greedy | 0.998 | 0.996-1.000 | 0.999 |
| | 410 (all) | random | 0.997 | 0.994-0.999 | 0.998 |
| 3 neg. control: ZEN bank -> MEND VAL | 410 | greedy | 0.377 | 0.27-0.49 | 0.371 |
| | 410 | random | 0.394 | 0.29-0.51 | 0.389 |
| 3b extra control: MEND bank -> ZEN VAL | 164 | greedy | 0.859 | 0.82-0.89 | 0.857 |

Compute: forward pass about 3.7 ms/image on the RTX 3060 (fp16, backbone+pooling only); a full image score including the bank search is a few tens of ms. Peak GPU memory 1.46 GB (this includes the 42k-patch bank and the greedy search). Greedy coreset build: about 3 s (20 photos), 6 s (50), 47 s (164), 248 s (410). The final deployed bank (10% of 50-160 photos, 5k-16k patches x 512 floats) is 10-35 MB.

## Reading the numbers
- Bags (D-MEND): healthy-only in-domain detection gives cluster AUC 0.78 (CI 0.69-0.87) with all 164 healthy photos, 0.70 with 50, 0.62 with 20. This is above the failed supervised cross-domain 0.625 only when the bank has 50 or more photos. At 20 photos it is indistinguishable from 0.625. It is far from reliable: at 0.78, many mold photos still score below healthy ones. The lower CI bound at "all" (0.69) clears 0.625, the 50-photo CI (0.60-0.80) does not clearly. The curve was still rising at 164 photos, so more photos would likely help.
- Mushroom-lab dataset (D-ZEN): about 0.995+ with only 20 healthy photos. This is very high and I suspect it is partly an easy-dataset effect (controlled lab backdrop, diseased classes visibly different, and train/val images from the same acquisition sessions), not proof the method is that good. Control 3b supports this: a bank built from bag photos (MEND) separates ZEN healthy from diseased at 0.86, i.e. ZEN anomalies are very visible to any bank.
- Cross-domain negative control (ZEN bank -> MEND): AUC 0.38, below chance. As expected, a healthy bank from another camera/scene does not transfer; the detector then mostly measures "different domain", which here inverts the ranking. So the bank must be built from photos taken with the new camera.
- Greedy beat random coreset by 0.02-0.06 AUC on MEND (all seeds' means); equal on ZEN. VAL was used to pick between these two.

## What it means for Marven
- The value comes from his own camera: collect healthy photos from the new camera first. Bag-domain evidence suggests roughly 50 healthy photos as a minimum (AUC about 0.70, usable only as a weak flag) and 150-200+ for a better, still imperfect (about 0.78) result; 20 photos is not enough.
- The lab-dataset result (0.995 with 20 photos) is an upper bound for an easy scene with clearly visible mold, not a prediction for his beds.
- Fits the laptop: 1.5 GB GPU peak at 256 px; resnet50 at 256 px is also feasible on CPU (rough guess: well under a second per photo, not measured here). Bank is tens of MB.
- It still needs a few of his own mold photos (or at least a few more evaluation photos) to set a threshold; AUC alone does not give an operating point.

## Limits
- Only 109 MEND VAL clusters (44 healthy, 65 mold) and CIs are wide (about +-0.09). The 20/50 photo runs use only 3 random subsets, so the subset noise (sd 0.04 at 50) is partly unaveraged. The "all" runs are single runs.
- Mendeley bags are not mushroom beds: different scene, background and lighting; mold is on bags there. Conclusions for his beds are by analogy only. MEND clusters are mostly 1-2 photos, so cluster-level is close to photo-level and gives little extra protection against near-duplicate leakage; any near-duplicates across train/val within the same cluster_key are separated by the split design, but I did not independently verify that.
- ZEN cluster_key equals the file path, so cluster-level there equals photo-level.
- Single backbone (ResNet50 a1_in1k), single image size, single coreset fraction. No DINOv2 or wide_resnet50 comparison was run (wide_resnet50 not cached). Results are with VAL only, no TEST confirmation, by design.
