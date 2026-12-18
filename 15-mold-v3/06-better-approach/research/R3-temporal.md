# R3 - Temporal / change-based and adaptation approaches for Marven's own fixed chamber camera

Date 2026-12-18. Read-only research; only this file written. Every URL below was opened with the fetch tool unless marked UNVERIFIED.
Context read: 07-mold-detection/INDEX.md (v2.2 = colour-rule time-lapse detector on grid cells; synthetic-only validation; green/teal 18/18 on synthetic CAM3-5, cobweb only WATCH-level, about 40% of healthy frames PAUSED; photo check AUC about 0.60 on public photos; no real mold time-lapse ever tested).
Evidence grades: A peer-reviewed on relevant data (mushroom/mold time-lapse), B peer-reviewed other data, C blog/repo, D speculation.
Effort-in-days and "data needed" figures are MY estimates (grade D) unless a source is cited. "Nitro" = the laptop; I could not verify its GPU (UNVERIFIED).

## 0. Headline finding on the literature

I found NO peer-reviewed paper that does mold detection from a fixed time-lapse camera inside a mushroom grow room. Searches for mushroom contamination/time-lapse anomaly detection returned only single-frame grading, Roboflow datasets, patents and molecular (PCR/LAMP) detection:
- Search digests only (not opened pages): contamination work is mostly single-frame; UNVERIFIED beyond that.
- Penn State green-mold page (visual cue = dense white mycelium then green sporulation): https://extension.psu.edu/green-mold-of-mushrooms (appeared in search; not opened, UNVERIFIED).
So every approach below borrows evidence from adjacent domains. Honest ceiling for evidence grade is B, mostly D for "does it work in his chamber".

## 1. Approaches

### 1. Aligned reference-frame differencing with per-patch temporal baselines (upgrade of v2.2, not a rewrite)
- What: register each frame to a reference with ECC (illumination-tolerant alignment), normalise exposure per frame (e.g. match patch statistics to a stable region/grey card), then keep a per-patch running baseline (median over last N days at the same time of day, because lights are on a schedule) and alarm on persistent, spatially growing deviation.
- Evidence: ECC criterion is zero-mean normalised correlation, so invariant to global brightness/contrast change (Evangelidis and Psarakis, TPAMI 2008, via mirror/catalog search results; paper itself not opened): https://www.academia.edu/5287415/Parametric_Image_Alignment_Using_Enhanced_Correlation_Coefficient_Maximization (search result only, UNVERIFIED page content). Deep change-detection survey names illumination variation, shadows, weather as the standing challenges (abstract opened): https://arxiv.org/abs/2105.01342 . Same survey's top CDnet-2014 scores 98-99% are scene-dependent splits (from search digest, UNVERIFIED on page) and do not transfer to mold.
- Expected accuracy: no cited number applies to mold. Grade D for his chamber. v2.2's own synthetic numbers (INDEX.md) are verification, not validation.
- Data needed: 2-4 weeks of continuous frames of healthy chamber (zero mold) at fixed interval, same lights schedule. Mold frames helpful but not required.
- Hardware: ESP32-CAM only captures; the differencing/ECC runs on Nitro. Realistic on-device differencing exists (see 6) but only crude.
- Effort: 3-5 days (reuse molddet2 grid; add ECC + time-of-day baseline).
- Licence: OpenCV (Apache-2.0, not opened; UNVERIFIED), own code.
- Evidence quality: D for mold; B for the components.
- Failure modes: growing mushrooms/pins are real change; misting/condensation on lens; lights/colour-temperature drift; camera nudged; humidifier fog; substrate drying changes colour. Needs masks (approach 4) and a persistence rule, which v2.2 already half has (that is why 40% of frames are PAUSED).

### 2. Normal-only patch anomaly detection trained on HIS healthy frames (PatchCore / EfficientAD / WinCLIP)
- What: learn "what my chamber looks like when fine" from images of his camera only; flag patches far from that memory. No mold images needed for training, which removes the cross-dataset problem that killed the public-photo classifier.
- Evidence:
  - PatchCore: "image-level anomaly detection AUROC of up to 99.6%" on MVTec AD, cold-start from nominal images only, "competitive results in the few samples regime": https://arxiv.org/abs/2106.08265 . Specific few-shot figures (16 shots 95.4, 50 shots 97.5, 1 shot 83.4) came from a search digest of the supplement, NOT opened: UNVERIFIED.
  - WinCLIP: zero-shot 91.8% (MVTec-AD) / 78.1% (VisA) classification AUROC; 1-normal-shot 93.1% / 83.8%: https://arxiv.org/abs/2303.14814 .
  - EfficientAD: "latency of two milliseconds and throughput of six hundred images per second" on a GPU; AUROCs not on abstract page: https://arxiv.org/abs/2303.14535 .
  - Anomalib library (Apache-2.0; includes PatchCore, PaDiM, STFPM, WinCLIP; claims OpenVINO export): https://github.com/openvinotoolkit/anomalib
- Relevance caveat: MVTec/VisA are rigid industrial objects under controlled light. A mushroom bed is a deformable, growing, texture-heavy scene; VisA's lower number (78-84%) is the better proxy. No cited number covers mushroom/mold.
- Data needed: roughly 50-300 healthy frames spanning the full crop cycle (pinning, growth, harvest, lights on/off, post-watering). The memory bank must contain every normal state or growth will be flagged (my estimate, D).
- Hardware: Nitro (CPU feasible for PatchCore at low rate; GPU faster; UNVERIFIED). ESP32: no (feature extractor too large; D).
- Effort: 3-6 days incl. evaluation on a few staged/real mold frames.
- Licence: PatchCore code in anomalib Apache-2.0 (above); WinCLIP in anomalib needs `[clip]` extra.
- Evidence quality: B (other data). 
- Failure modes: harvest and new flush = "anomaly"; mushroom growth stages absent from memory; condensation/fog; high false-alarm rate is the expected failure (aligned with INDEX.md note that v2 suppresses many frames). Use as a "look here" heat map confirmed by approach 3's growth rule, not as a standalone alarm.

### 3. Segment suspect region, then alarm on AREA GROWTH over frames
- What: segment candidate mold region per frame (classic colour/texture first; SAM-family second), track region area/centroid across frames; raise alarm when a region persists and expands monotonically (mold) vs shrinks/moves/appears with the cap structure (mushroom).
- Evidence for growth as signal:
  - Lesion growth modelled from fixed-setup daily images with Random Forest pixel classifiers (balanced accuracy above 0.82 on independent ground truth) plus Fisher-KPP fit; pea / Petri dish, not mushroom: https://pmc.ncbi.nlm.nih.gov/articles/PMC10695395 . Code: https://plmlab.math.cnrs.fr/ymammeri/lesionkpp (link stated on the page; repo not opened, UNVERIFIED).
  - MoldVision (smartphone, daily imaging of 161 clinical mold isolates on agar, VGG16): ROC-AUC 92.7 +/- 1.8% overall but early Days 1-2 F1 only 38.8 +/- 3.5% vs 92.1 +/- 2.8% on Days 3-5: https://datadryad.org/dataset/doi:10.5061/dryad.cjsxksnj4 . Takeaway: early mold is hard to see, so a growth-over-time rule must tolerate slow detection; licence not named, download needs login.
  - Fungal time-series (segmentation + time-series prediction) for controlled growth, no accuracy numbers on abstract: https://arxiv.org/abs/2409.05171
- SAM2: promptable video segmentation with memory; code and checkpoints Apache-2.0; install needs CUDA kernel compile, no CPU guidance on page; speeds quoted on A100 (tiny 91.2 FPS, large 39.5 FPS): https://github.com/facebookresearch/sam2 . Paper: https://arxiv.org/abs/2408.00714 (claims fewer interactions for video segmentation; no mold data).
- SAM (v1) Apache-2.0: https://github.com/facebookresearch/segment-anything
- PerSAM: one-shot, one reference mask, training-free; PerSAM-F trains 2 parameters in 10 s; MIT licence; optional MobileSAM backbone (`--sam_type vit_t`): https://github.com/ZrrSkywalker/Personalize-SAM
- Expected accuracy: no mold-specific cited number for SAM. SAM would need prompts: either his one-time clicks on the first mold frame (works for tracking an already-seen patch) or colour-rule seeds from v2.2 (works for "growth of a flagged region"). Cannot find early, undetected mold by itself.
- Data needed: classic route 20-50 hand-outlined mold masks from his own camera (training a small pixel classifier like the RF in the lesion paper); SAM route 0 training images, a few prompts.
- Hardware: Nitro. ESP32: only capture; per-region area could be computed on-device from a crude colour threshold but not reliably (D).
- Effort: classic colour/texture + connected-component tracking 3-5 days; add SAM2/PerSAM refinement +3-5 days.
- Evidence quality: B (growth-as-signal), C/B for SAM.
- Failure modes: mushroom caps (white/green-tinted, growing) are also expanding regions: must be masked (approach 4); casing soil patches; reflections on water droplets; cobweb mold is thin/white and low-contrast (v2.2 already could not call it by colour).

### 4. Learn "mushroom" so it is subtracted from the change signal
- What: train/fine-tune an instance segmenter for mushroom caps (the main legitimate source of change), exclude their masks and their growth envelope when scoring mold; also report cap-area growth as a second output.
- Evidence: public white-button-mushroom data on a fixed rig:
  - Mendeley RGB-D time-series, rail-mounted ZED Mini, 129 stitched mosaics every 10 min, COCO instance masks, CC BY 4.0: https://data.mendeley.com/datasets/8n6nr43gk3
  - M18K (2000 RGB-D images; time-lapse subset 3838 images from 8 scenes, 15 min step, labels generated by YOLOv8, no separate metrics): Mask R-CNN R50 1280 px AP 0.866 on instance segmentation; code/models on GitHub github.com/abdollahzakeri/m18k (link from paper; repo not opened, UNVERIFIED): https://mdpi.com/2073-431X/14/5/199 (also arXiv https://arxiv.org/pdf/2407.11275, not opened).
- Caveat: those datasets are on different cameras and different species; the prior Marven problem (domain shift) applies. Use as pre-training then fine-tune on 20-100 of his own frames (see 5).
- Data needed: 20-100 own frames with cap masks (SAM-assisted labelling can speed this; D).
- Hardware: Nitro; ESP32 no.
- Effort: 3-5 days.
- Licence: Mendeley CC BY 4.0 (page stated); M18K code licence not stated on the paper page (UNVERIFIED).
- Evidence quality: B (relevant objects, different camera).
- Failure modes: occlusion in clusters (dominant difficulty cited by search digest only, UNVERIFIED); species other than his.

### 5. Domain adaptation / robustness tricks for any learned component
Ranked by cost.
- 5a. Per-camera normalisation (gray-world/white balance against a fixed reference card or fixed bed region, per-frame histogram/exposure matching), plus camera-shift augmentation (colour jitter, white-balance shifts, blur, JPEG, gamma) for any trainer. No source opened; this is classical practice: UNVERIFIED as a cited number. Effort 1-2 days. Needs 0 mold images. Works with approach 1 immediately; ESP32 can lock AWB/AEC/gain so frames are comparable (esp32-camera settings; not opened, UNVERIFIED).
- 5b. BN-statistics adaptation (AdaBN): replaces normalisation statistics with target-domain ones, parameter-free, "complementary" to other methods; abstract gives no numbers: https://arxiv.org/abs/1603.04779 . Cheap if the classifier uses BatchNorm; a few hundred unlabelled frames from his camera suffice (D). Effort 0.5-1 day.
- 5c. TENT (entropy minimisation at test time): ImageNet-C ResNet-50 error 44.0% online / 42.3% offline vs 49.9% BN-only; CIFAR-10-C (severity 5) 14.3% vs 17.3% BN vs 40.8% source; needs batches (64 ImageNet / 128 others): https://ar5iv.labs.arxiv.org/html/2006.10726 . These are synthetic corruptions.
  Warning: a 13-method benchmark finds TTA gains on natural shift (DomainNet, Office-Home) far less consistent, some methods fall below source-only (PredBN on Office-Home, MEMO on both), and "no method" is strong across all shifts: https://arxiv.org/html/2307.03133v1 . Camera-to-camera is a natural shift, so do not expect miracles. Effort 1-2 days. Grade B but for a different shift.
- 5d. Few-shot fine-tuning with a handful of labelled target images: Few-shot Metric Domain Adaptation (about 10 target images per disease, avg +8.5 F1 points over fine-tuning on same data, +11.1 to 29.3 over no target data; 223,015 leaf images / 3 crops): https://arxiv.org/abs/2412.18859v1 . Cross-domain few-shot (Pest to field-crop-disease): 5-shot 80.13% (BDC), 83.61% (NML); weaker with dissimilar source (Cars 5-shot 73.61 / 63.17): https://pmc.ncbi.nlm.nih.gov/articles/PMC11688362/ . Plant-disease domain, grade B; transfer to mushroom mold unknown.
  Why it matters here: the lab-to-field collapse is typical. A PlantVillage-trained model "collapses to 12.88%" on PlantDoc (disease F1; HiLeaD model): https://arxiv.org/abs/2610.04456 ; pooled training lifted PlantDoc to 39.64%. This parallels Marven's AUC 0.62 and argues for training/validating on his own camera.
  Needs 20-100 own labelled mold frames: the bottleneck, as real mold on his shelf may not exist yet.
- 5e. Self-training / pseudo-labels on unlabelled own frames: mentioned in TTA benchmark above (contrastive TTDA methods NRC, AdaContrast did best on natural shift); no mold evidence. Effort 3-5 days. Grade B/D.

### 6. What is realistic on ESP32-CAM
- Capture on a fixed schedule with AEC/AWB/gain locked and flash/lights consistent, timestamp, upload JPEG: realistic, the real value of the ESP32 here.
- On-device crude differencing exists: 320x240 grayscale, 32x24 block grid, per-block relative-difference threshold 0.2 and image threshold 0.1, 25 fps on M5Stack camera with nearest-neighbour downscale; author notes single-pixel sampling is noisy and the code divides by the previous block value (zero risk): https://eloquentarduino.github.io/2020/05/easier-faster-pure-video-esp32-cam-motion-detection . That is motion detection on seconds-scale, not mold detection on day-scale.
- Do not attempt: PatchCore/SAM/ECC on ESP32 (D). A coarse per-block mean colour (e.g. 16x12 blocks) logged to Nitro each interval is feasible and cheap (D, extrapolated from the above).
- Search snippet only (UNVERIFIED): lighting changes often trigger false motion on ESP32-CAM; stable 5 V supply needed (physicsforums thread).

## 2. Comparison table

| # | Approach | Data from his camera | Nitro / ESP32 | Effort (est.) | Licence | Evidence | Main failure |
|---|---|---|---|---|---|---|---|
| 1 | Aligned diff + per-patch time-of-day baseline | 2-4 wk healthy frames | Nitro; ESP32 capture only | 3-5 d | own / OpenCV | D (comp. B) | mushroom growth, fog, lights |
| 2 | PatchCore/EfficientAD/WinCLIP on healthy frames | 50-300 healthy frames, all growth stages | Nitro; ESP32 no | 3-6 d | Apache-2.0 (anomalib) | B | growth/harvest = anomaly, false alarms |
| 3 | Segment region + area-growth alarm (classic, SAM2/PerSAM) | 20-50 masks (classic) or few prompts | Nitro (GPU for SAM2); ESP32 no | 3-5 d (+3-5 SAM) | Apache-2.0 / MIT | B / C | caps are also growing regions; cobweb faint |
| 4 | Mushroom-cap segmenter to mask normal growth | 20-100 labelled frames | Nitro | 3-5 d | CC BY 4.0 data | B | domain shift, clusters |
| 5a | Colour normalisation + locked ESP32 exposure | 0 | Both | 1-2 d | n/a | D | cannot fix hue shifts from mold-like lighting |
| 5b-c | AdaBN / TENT | a few hundred unlabelled | Nitro | 1-2 d | n/a | B | inconsistent on natural shift |
| 5d | Few-shot fine-tune | 20-100 labelled | Nitro | 2-4 d | n/a | B | needs real mold labels |
| 6 | ESP32 block diff | 0 | ESP32 | 1-2 d | MIT-style (UNVERIFIED) | C | lights/exposure triggers, wrong time scale |

## 3. Cross-cutting failure modes (all approaches)
1. Growing normal mushrooms are real change: need cap masking (4), persistence over multiple hours, and shape/colour consistency with cap vs mat-like spread.
2. Watering/misting: sudden global darkening/glare then recovery in hours; mold does not recover. Use recovery-time gating (v2.2 does PAUSED, which costs coverage).
3. Lights on/off and auto-exposure drift: compare same time-of-day, lock exposure/WB on the ESP32, use ECC/zero-mean metrics.
4. Condensation on lens/film: global blur/haze; detect via sharpness and exclude.
5. No true positives yet: with no real mold time-lapse, any accuracy claim is unmeasurable. This is the binding constraint, more than model choice.
6. Early mold is intrinsically hard: MoldVision F1 38.8% on days 1-2 vs 92.1% on days 3-5 (see 3), so set expectations for detection delay.

## 4. Gaps / UNVERIFIED list
- No peer-reviewed mushroom-room time-lapse mold detector found (search digests only).
- PatchCore few-shot table values; M18K GitHub licence; lesionkpp repo; OpenCV licence; esp32-camera AWB/AEC lock; Nitro GPU; Kudo FMDA dataset names.
- PlantDoc numbers: the 98.9% to 11.5% pair came from search digests (https://arxiv.org/pdf/2610.04456 PDF was unreadable); the opened abstract only gives 12.88% and 39.64%.
- Bread/wall mold works (YOLOv9 wall mold about 76% from a search digest; page 403): UNVERIFIED and not time-series.

## 5-line summary
1. No published fixed-camera mushroom-mold time-series detector exists in what I could open; all evidence is adjacent (industrial anomaly, lesion growth, plant-disease DA).
2. Best fit to his constraint (own camera, few/no mold images): normal-only anomaly models (PatchCore/WinCLIP, grade B) as a "where to look" map, combined with growth-over-time confirmation of segmented regions (grade B/D).
3. Growing mushrooms are the dominant false-change source; a cap segmenter (CC BY 4.0 data available) plus persistence/recovery gating is needed more than a better classifier.
4. TTA/AdaBN/few-shot fine-tuning help only modestly and inconsistently on natural shift (benchmark opened); 20-100 labelled own-camera mold frames matter more than any trick.
5. ESP32-CAM should just capture with locked exposure on a fixed schedule; all analysis on the Nitro.

## Recommendation
Do approach 1 + 5a first (about 1 week): lock exposure/WB on the ESP32, collect 2-4 weeks of healthy-chamber frames at fixed times of day, add ECC alignment and per-patch time-of-day baselines to molddet2. In parallel start approach 2 (PatchCore via anomalib on those healthy frames) as a heat-map-only second opinion, and approach 4 for mushroom masking. Add approach 3 (area-growth tracking, PerSAM/SAM2 only if the Nitro has a CUDA GPU) once any real or deliberately seeded mold patch (e.g. a sacrificial contaminated bag or a safe stand-in) gives true positives. Judge success only on his own camera with a pre-registered rule; do not report accuracy until at least a few real events exist.
