# R1 - Unsupervised / healthy-only anomaly detection for a fixed chamber camera

Date: 2026-12-18. Read-only research; nothing downloaded or run.
Convention: URL = I opened it (WebFetch) this session. "SNIPPET" = seen only in a web-search result summary, page not opened. UNVERIFIED = could not confirm.
Evidence grades: A = peer reviewed on relevant data, B = peer reviewed on other data, C = blog/repo only, D = speculation.
Important: NO method below has a published result on mushroom beds. All mushroom relevance is extrapolation (grade D for transfer), even where the method itself is grade B.

## 0. Why this fits your problem

Your failure was domain shift (public photos -> your camera). Healthy-only anomaly detection trains ONLY on your camera's normal images, so
the domain is matched by construction. No labelled mould images are needed to train. Abnormal images are needed only to choose a threshold and to
report honest numbers in the FYP report.
Search for mushroom-specific anomaly detection found only supervised work (Roboflow contamination detector, MDPI CNN comparison on 3,195 images
of diseased/healthy Agaricus bisporus) and none using PatchCore-style methods (SNIPPET: web search, no mushroom + unsupervised hits).
Closest relevant application I could open: healthy-only one-class detection on Chlorella cultures (hyperspectral, not RGB; iForest/OC-SVM/autoencoder
trained on 280 normal spectra; best OC-SVM AUC 0.87, CI 0.79-0.95; tiny test set of 4 contaminated, 24 N-depleted, 43 normal): https://jyx.jyu.fi/jyx/Record/jyx_123456789_105693
-> shows the paradigm works for culture contamination, grade B, different modality.

## 1. Method-by-method

### 1.1 PatchCore (Roth et al., CVPR 2022)
- How: Extract mid-level patch features (ResNet layers 2-3) from healthy images, subsample into a "coreset" memory bank. At test time score each patch by
  distance to nearest memory patch; image score = max patch score.
- Accuracy: "up to 99.6%" image AUROC on MVTec AD (cold-start, normal images only), "competitive in the few samples regime": https://arxiv.org/abs/2106.08265
  (v1 abstract said 99.1%, SNIPPET). Transfer to messy organic scenes: unknown/likely much lower, see section 2.
- Data: tens to a few hundred healthy images from your camera across the day/lighting cycle and growth stages. The paper gives no minimum count (abstract only);
  I have no verified number. Abnormal images: not for training; ~20-50 for threshold calibration is my suggestion (D).
- Compute: Reference repo says "majority of experiments should not exceed 11GB of GPU memory" (https://github.com/amazon-science/patchcore-inspection).
  That exceeds RTX 3060 6GB at default settings; mitigate with smaller input, 1-10% coreset (repo examples use -p 0.1 and -p 0.01), CPU/faiss search. Anomalib
  v2.3.0 notes mention PatchCore half-precision training (SNIPPET, PyPI search result). Laptop feasible with care. ESP32: no; run on a PC/Raspberry Pi 5/Jetson
  edge server receiving frames over Wi-Fi.
- Effort: 3-5 days (collect data 1+ day, train in anomalib, threshold, eval).
- Licence: Apache-2.0 (reference repo, verified above; anomalib reimplementation Apache-2.0).
- Evidence: A for MVTec (industrial), D for mushrooms. Overall B.

### 1.2 PaDiM (Defard et al., 2020)
- How: Frozen pretrained CNN embeddings per patch position; fits a multivariate Gaussian at each position from healthy images; Mahalanobis distance as score.
- Accuracy: abstract claims it beats prior SOTA on MVTec AD and STC, no numbers given on the page: https://arxiv.org/abs/2011.08785. PatchCore 99.1% vs PaDiM 97.9% is
  from a secondary summary only (SNIPPET, UNVERIFIED).
- Key failure for you: per-position Gaussians assume ALIGNED images. Fixed camera helps, but mushroom positions change as they grow. The authors did extend
  evaluation to non-aligned datasets (same URL), but a per-position model of a scene with moving organic content is a poor assumption (D).
- Data: ~100-300 healthy images (D). Compute: light; laptop OK. ESP32: no.
- Effort: 2-4 days. Licence: Apache-2.0 via anomalib (anomalib names Padim among its models; https://github.com/open-edge-platform/anomalib). Evidence: B.

### 1.3 EfficientAD (Batzner et al., WACV 2024)
- How: Tiny student network learns to mimic a pretrained teacher on healthy images; disagreement = anomaly. A small autoencoder adds "logical" anomaly detection.
- Accuracy: MVTec AD mean AU-ROC 98.8% (S) / 99.1% (M); VisA 97.5% / 98.1%; 2.2 ms / 4.5 ms per image on RTX A6000; trains 70k iterations: https://arxiv.org/html/2303.14535
  (I read only the first 100,000 of 138,676 characters). Stated limit: fine-grained logical anomalies remain a challenge.
- Data: no stated minimum image count in what I read; community repo does not state it either (https://github.com/nelson1425/EfficientAD). Reproducing the paper
  needs ImageNet-like general images for distillation (same repo). Plan 200-1000 healthy images (D).
- Compute: Training feasible on a 6GB laptop GPU with the small model (D, not verified); inference at ms scale. ESP32: no, but this is the best candidate for
  a Jetson/RPi-class edge box (D). Anomalib lists EfficientAd (SNIPPET only, DeepWiki result; model list page not enumerated).
- Effort: 3-5 days. Licence: unofficial repo Apache-2.0 (verified). Original authors' code licence UNVERIFIED. Evidence: B.

### 1.4 FastFlow (Yu et al., 2021)
- How: 2D normalizing flow on frozen backbone features learns the density of healthy features; low likelihood = anomaly.
- Accuracy: "99.4% AUC in anomaly detection" on MVTec AD: https://arxiv.org/abs/2111.07677 (speed only described qualitatively).
- Data/compute: similar to PaDiM/STFPM; trained network but small. Laptop OK (D). Effort 3-5 days. Licence: via anomalib (FastFlow in anomalib UNVERIFIED on the
  page I read, which only named Patchcore, Padim, Stfpm, WinCLIP, UniNet). Evidence: B.

### 1.5 STFPM (Wang et al., 2021)
- How: Pretrained teacher + same-architecture student trained on healthy images; multi-scale feature-pyramid difference is the anomaly map.
- Accuracy: abstract says "highly competitive" on MVTec, gives no numbers: https://arxiv.org/abs/2103.04257. Do not quote a number.
- Data: ~100-300 healthy images (D). Compute: laptop OK; ESP32 no. Effort 2-4 days. Licence: Apache-2.0 via anomalib (names Stfpm). Evidence: B.

### 1.6 AnomalyDINO (Damm et al., WACV 2025) - most relevant for tiny datasets
- How: PatchCore-like nearest-neighbour on DINOv2 patch features, training-free. A memory bank built from a few healthy images (rotation-augmented, optional PCA masking
  of the foreground).
- Accuracy: one-shot MVTec AD image AUROC 96.6% (prev SOTA 93.1%): https://arxiv.org/abs/2405.14529. Repo table (DINOv2-S/14 at 672 px): MVTec 96.6 (1-shot) ->
  98.4 (16-shot); VisA 87.4 -> 94.8 (https://github.com/dammsi/AnomalyDINO). The VisA numbers (more complex, cluttered objects) are the better proxy for
  your scene: expect lower than MVTec (D).
- Data: 1-16 healthy "shots" tested. For your camera I would still use 50-200 for coverage of lighting/growth states (D). Zero abnormal images for the model.
- Compute: faiss GPU (CUDA 12) or faiss-cpu with --faiss_on_cpu; DINOv2-S is small, fits 6GB (D, not measured). ESP32: no; edge server.
- Effort: 1-3 days (shortest path; custom data layout object/train/good is documented in repo). Licence: code Apache-2.0; DINOv2 Apache-2.0; DINOv3 has its own
  licence (repo page above). Also in anomalib v2.3.0 (SNIPPET). Evidence: B (WACV, industrial).

### 1.7 WinCLIP (Jeong et al., CVPR 2023)
- How: CLIP with sliding windows and text prompts ("normal/damaged X") -> zero-shot anomaly score; WinCLIP+ adds a few normal reference images.
- Accuracy (AUROC cls/seg): zero-shot MVTec 91.8/85.1, VisA 78.1/79.6; 1-normal-shot MVTec 93.1/95.2, VisA 83.8/96.4: https://arxiv.org/abs/2303.14814
- Data: zero, or 1-few normals. Useful as a no-training sanity baseline with text like "mushroom covered in white mould" (D). CLIP knows mould/mushroom concepts,
  so text can partly stand in for abnormal data - the one method here that exploits language prior.
- Compute: ViT-B CLIP on 6GB OK (D). ESP32 no. Effort 1-2 days. Licence: anomalib offers WinCLIP via [clip] extra (https://github.com/open-edge-platform/anomalib);
  the original AWS code licence UNVERIFIED. Evidence: B.

### 1.8 anomalib (library, not a method)
- Apache-2.0, 20+ models (SNIPPET count), Python>=3.11, PyTorch 2.10+, OpenVINO export for Intel hardware and "edge inference" listed; v2.9.0 announced:
  https://github.com/open-edge-platform/anomalib . Models named on page: Patchcore, Padim, Stfpm, WinCLIP, UniNet. Use it as the single harness for all
  comparisons on your data. Evidence: C (repo), but widely used.

## 2. How much does MVTec accuracy transfer to organic scenes?

Honest answer: unknown for mushrooms; evidence suggests a LARGE haircut.
- MVTec AD is saturated and aligned. "Models with 99.9% image-level AUROC on MVTecAD show significant degradation on real-world data"; on real-world drifting
  data PatchCore image AUROC fell from 71.9 to 70.3 under natural drift (AeBAD), and in a synthetic drift test PatchCore average AUROC fell 91.6 -> 74.4
  while its operating-point metric PG2 fell 40.9 -> 14.2: https://arxiv.org/html/2503.23451v1 (arXiv preprint; I treat as grade B/C).
  Takeaway: AUROC hides that fixed thresholds break under drift.
- Same paper: contamination of "normal" training data matters. 16% anomalous images mixed into training dropped PatchCore AUROC 89.2 -> 84.7. So curate the
  healthy set; do not include already-mouldy frames.
- Lighting benchmark: MVTec AD 2 (multi-illumination). PatchCore AU-PRO@0.3 reportedly falls 92.7 -> 53.8 vs MVTec AD (SNIPPET from a secondary paper which itself warns the
  gap conflates categories/defects; I did not open the primary MVTec AD 2 paper) - treat as UNVERIFIED.
- RAD robustness benchmark (viewpoint, uneven illumination, blur; 11 methods): memory-bank methods (PatchCore family) are more robust; foundation-model features promising:
  https://arxiv.org/abs/2406.07176 -> supports PatchCore/AnomalyDINO over trained student-teacher models for lighting variation.
- Organic background clutter: no mushroom or crop benchmark was found that reports PatchCore/PaDiM numbers (searches returned only a student fruit-defect benchmark
  without opened results). Therefore expected AUROC on your chamber: D grade. Plan your own held-out test with real abnormal frames.

## 3. Failure modes for a mushroom chamber and mitigations

1. Normal growth looks "anomalous" (pins -> primordia -> fruiting; flushes harvested). A static healthy bank from week 1 flags week 3.
   Mitigation: build the healthy bank across the full cycle (all stages, several flushes); or stage-specific banks selected by day-since-inoculation / a simple
   classifier; or crop each bag/tray ROI and train per-ROI. Re-fit after each cycle.
2. Lighting changes (lamp on/off, daylight through door, white balance auto).
   Mitigation: lock exposure/white balance/gain on the camera; fixed LED; capture healthy images at all lamp states; colour/brightness augmentation; prefer memory-bank
   methods (RAD result above). Set threshold per lighting state.
3. Moisture/condensation, misting droplets, lens fog, surface sheen on substrate: these produce bright specular patches that score as anomalies.
   Mitigation: include misted/wet healthy images in the bank; capture right before/after misting consistently or exclude post-mist frames; heated/anti-fog lens window; consider
   scoring with temporal persistence (alarm only if anomaly persists over N frames, e.g. 3 of 5 captures; D).
4. Camera drift (bumped mount, focus shift, dust). Mitigation: rigid mount, marker/reference patch, daily "alignment check" (feature match to a reference frame), alarm if
   drift exceeds a threshold; re-fit if moved. PaDiM is most sensitive to this; PatchCore/AnomalyDINO least (patch matching is position-agnostic).
5. Threshold instability: fixed thresholds fail under drift even when AUROC looks fine (see Beyond Academic Benchmarks above). Mitigation: calibrate on a held-out healthy
   set per condition, report operating-point metrics (false alarms per day, detection rate), use a running healthy-score baseline, alarm on deviation from the camera's own
   rolling median.
6. Early mould is tiny, white, low contrast against white mycelium. A mycelium-white mould vs. healthy white mycelium may be nearly indistinguishable in RGB.
   Mitigation: higher input resolution/tiling; get real mould frames (even 10-20) just for validation; if still weak, add a small supervised head later (D).
7. Dirty "normal" data: training set including early-contaminated frames (16% contamination cost ~4.5 AUROC points in the paper above). Mitigation: curate by eye.
8. Camera angle sees objects that legitimately appear (hands, trays, labels). Mitigation: mask ROI, ignore during staff hours, or exclude by schedule.

## 4. Hardware reality

- RTX 3060 6GB laptop: AnomalyDINO (small ViT) and EfficientAD-S inference are comfortable (D); PatchCore reference needs more than 6GB at defaults, use reduced image size,
  small coreset ratio, half precision (anomalib), or CPU faiss. Training EfficientAD on 6GB needs checking (UNVERIFIED).
- ESP32 (or ESP32-CAM): none of these run on-device (D). Realistic architecture: ESP32-CAM uploads one frame every few minutes over HTTP/MQTT -> PC/Pi/Jetson/laptop runs the model
  -> result written to dashboard/alert. A frame every 5-15 min is plenty for mould, so latency is irrelevant. OpenVINO export (anomalib) allows Intel mini-PC deployment.
- ESP32-CAM image quality (OV2640, no real exposure lock) is itself a lighting/drift hazard; a USB/Pi camera with manual exposure may serve better (D).

## 5. Comparison table

| Method | MVTec AD image AUROC (cited) | Healthy imgs needed (D) | Train? | 6GB laptop | ESP32 | Days | Code licence | Evidence |
|---|---|---|---|---|---|---|---|---|
| AnomalyDINO | 96.6 (1-shot) to 98.4 (16-shot) | 1-200 | no | yes | no | 1-3 | Apache-2.0 | B |
| PatchCore | up to 99.6 | 100-500 | no (bank) | tight, tune | no | 3-5 | Apache-2.0 | B |
| EfficientAD | 98.8 S / 99.1 M | 200-1000 | yes | probably | edge box only | 3-5 | Apache-2.0 (unofficial repo) | B |
| FastFlow | 99.4 | 200-500 | yes | probably | no | 3-5 | via anomalib (unverified) | B |
| PaDiM | no number verified | 100-300 | no | yes | no | 2-4 | Apache-2.0 (anomalib) | B |
| STFPM | no number verified | 100-300 | yes | yes | no | 2-4 | Apache-2.0 (anomalib) | B |
| WinCLIP | 91.8 zero-shot; 93.1 1-shot | 0-few | no | yes | no | 1-2 | AWS repo unverified; anomalib | B |
All "mushroom bed" transfer = D. Image-count column is my planning guess, not a paper claim.

## 6. Suggested experiment design (for the FYP write-up)

1. Fix the camera (manual exposure/WB, rigid mount). Log 2-4 weeks of healthy frames at fixed interval; keep full growth cycle.
2. Split by TIME, not randomly (neighbouring frames are near duplicates -> leakage).
3. Collect even 20-50 real mould frames (own chamber, or deliberately seeded spare bag) as TEST ONLY.
4. Run anomalib harness: AnomalyDINO, PatchCore, EfficientAD, WinCLIP; report image AUROC AND false alarms/day at fixed detection rate.
5. Stress test: lights on/off, mist, camera nudged 1 cm - report degradation honestly.

## 7. Five-line summary

1. Healthy-only anomaly detection removes the cross-camera problem because training uses only your own chamber images; no public mould data is needed.
2. Published AUROCs (96-99.6% on MVTec AD) will NOT transfer directly; real-world drift benchmarks show big drops and fixed thresholds failing, and there is no mushroom evidence at all.
3. Memory-bank methods (PatchCore, AnomalyDINO) are the best fit: no training, position-agnostic, more robust to uneven lighting per the RAD benchmark.
4. Main risks are normal growth/misting/lighting looking anomalous and white mould vs white mycelium; fight with full-cycle healthy data, locked exposure, ROI crops, persistence alarms.
5. ESP32 only captures; inference runs on a laptop/Pi/Jetson/mini-PC; all candidate code is Apache-2.0 (WinCLIP original unverified).

## 8. Recommendation for Marven's camera

Start with AnomalyDINO (1-3 days, DINOv2-S, Apache-2.0, built into anomalib) on a rigid camera with locked exposure, using 50-200 curated healthy frames across the growth cycle,
with PatchCore as the second baseline. Evaluate on a time-split test containing at least 20 real mould frames and report false alarms per day, not only AUROC.
Add a persistence rule (alarm after several consecutive anomalous captures) and a daily alignment check. Treat EfficientAD as the later upgrade if you need speed on an edge box.
If early white mould proves invisible against white mycelium, the fallback is a small supervised classifier fine-tuned on your own camera's frames (needs labels).

## 9. Source status

Opened: arxiv 2106.08265, 2303.14535 (html, partial), 2405.14529, 2303.14814, 2011.08785, 2111.07677, 2103.04257, 2503.23451v1, 2406.07176; GitHub
open-edge-platform/anomalib, amazon-science/patchcore-inspection, dammsi/AnomalyDINO, nelson1425/EfficientAD; jyx.jyu.fi Chlorella record.
Search-snippet only (UNVERIFIED): PatchCore 99.1 vs PaDiM 97.9 comparison; MVTec AD 2 PatchCore 92.7 -> 53.8 AU-PRO; anomalib v2.3.0 half-precision/AnomalyDINO; model count "20+";
mushroom-literature negative result (my searches, not exhaustive).
