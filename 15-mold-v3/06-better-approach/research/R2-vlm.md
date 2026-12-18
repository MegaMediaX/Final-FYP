# R2: Zero-shot / few-shot VLM and foundation-model approaches for a fixed chamber camera

Scope: CLIP/OpenCLIP/SigLIP, DINOv2/v3 prototypes, local VLMs (Ollama on Nitro, RTX 3060 6GB), hosted VLM on flagged frames.
Evidence grades: A = peer-reviewed on relevant data, B = peer-reviewed/preprint other data, C = blog/repo, D = speculation.
Note: nearly all sources below are arXiv preprints (not confirmed peer-reviewed); I grade them B at best. No source tests mushroom chambers. So no row can be A.

## 0. What the literature actually says (all URLs opened)

1. Zero-shot CLIP is poor on plant disease. Table 2 of the in-the-wild benchmark (MVPDR): zero-shot CLIP accuracy 8.42% PlantVillage (38 classes), 35.84% PlantDoc, 25.94% PlantWild.
   https://arxiv.org/html/2408.03120
   Relevance: many-class problem. His task is few-class (healthy / mold / maybe pins), so chance is much higher; do not transfer these numbers directly.
2. A CVPPA 2025 extended abstract was reported (via search snippet only; PDF unreadable when fetched) to say naive CLIP gets <=10% on PlantVillage and prompt engineering reaches 32.0%. UNVERIFIED (snippet only): https://cvppa2025.github.io/assets/ExtendedAbstracts/9.pdf
3. Few-shot with a frozen CLIP backbone and 16 shots/class (MVPDR table 1): PlantDoc 41-59% (KNN 41.19, CoOp 57.03, Tip-Adapter-F 58.61); PlantWild 36-52%; PlantVillage up to 85.2%. Lab-to-wild gap is ~30 points even with labels. Note CLIP-Adapter scored 26.84% on PlantVillage, so adapter choice matters.
   https://arxiv.org/html/2408.03120
4. Domain-specific CLIP (SCOLD, 171M params) averages 34.80% zero-shot over 10 OOD plant datasets vs CLIP 31.70%, SigLIP2 33.92%, BioCLIP 29.66%. Few-shot linear probe: accuracy rises with shots, 1-shot is weak, 16-128 shots competitive. Authors note LeafNet images are fixed-distance, limiting field claims. Weights on HF (enalis/scold), metadata says CC BY-SA 4.0.
   https://arxiv.org/html/2505.07019
5. LeafBench (multiple-choice VQA, 2,570 images): GPT-4o healthy-vs-diseased (HDC) 92.5%, Gemini 2.5 Pro 88.3%, SCOLD 96.3%, disease ID: GPT-4o 85.3%, Gemini 78.5%, SCOLD 95.9%. Generic CLIP/SigLIP2 often near chance on fine-grained tasks. Random chance for HDC is 50%. Multiple-choice only, on a clean lab-style dataset.
   https://arxiv.org/html/2602.13662
6. Open-weight VLMs across 372 agricultural datasets: best model 54.9% multiple-choice, 35.6% open-ended; open-ended costs 12.0-27.7 points; models rarely answer "none of the above". A YOLO11 trained on just 10 labelled images/class reached 77.3% top-1, beating every VLM.
   https://arxiv.org/abs/2512.15977
   This is the single most relevant datapoint: ~10 labelled images per class from the target domain beat zero-shot VLMs.
7. Hallucination study (tomato healthy vs bacterial spot, Gemma/LLaVA/Qwen/MiniCPM): zero-shot 63.0-75.5% accuracy; one reference image per class lifted Gemma to 86.8% (MiniCPM only to 68.3%). Errors both ways: healthy flagged as diseased, diseased missed. MiniCPM F1 0.46 at 63.0% accuracy.
   https://arxiv.org/html/2605.27595
8. MLLM as arbiter on PlantDoc (Gemma 4 E4B): CNN fusion 63.9% -> 68.5% with the MLLM, gain concentrated on images where CNNs disagree (41.7% of images). Qwen3.5 4B over-flagged critical risk by 3.5-14.4 points. Calibration-dependent. Hardware not stated in the abstract.
   https://arxiv.org/abs/2608.24934
9. DINOv2 under shift (rice leaf, 3 datasets, 5,419 images): the DINOv2 linear probe collapses cross-dataset like CNNs; the authors blame acquisition conditions, not architecture. Strong augmentation gave +0.070 macro-F1 (15/18 pairs positive); AdaBN hurt. (A search snippet quoted F1 0.721 in-dataset / 0.451 cross-dataset; the abstract page I opened gave no such figures, so those two numbers are UNVERIFIED.)
   https://arxiv.org/abs/2609.31709
   Key lesson: a foundation backbone does NOT remove domain shift. Training/prototypes must come from HIS camera.
10. Few-shot detection of mould colonies (petri dishes, not mushroom chamber): MaskDINO-Swin with 25 training images reached 67.3% colony-count accuracy (CA@10) vs 73% for YOLOv9 trained on 4,000; SAM2 poor (10.2%) and mistook artifacts for colonies. Shows ~25-150 labelled images can be enough when the camera is fixed. Requires box/mask annotation.
    https://arxiv.org/html/2510.00561v1

Not found: any paper applying CLIP/DINOv2/VLMs to mushroom cultivation contamination (search returned only a Roboflow dataset of 4,763 images, molecular assays, and a non-peer-reviewed blog). Treat mushroom-specific accuracy as UNKNOWN.
https://universe.roboflow.com/mushroom/contamination-detection (listing only; not evaluated by me)

## 1. Approach table

Legend for hardware: Nitro = Acer Nitro, RTX 3060 6GB, Ollama :11434.

### A1. OpenCLIP / SigLIP zero-shot prompting ("a photo of green mold on mushroom substrate" vs "healthy white mycelium")
- Expected accuracy: no relevant number. Proxy: 25.9-35.8% on 30+ class in-the-wild plant sets (source 1), but that is many-class. For binary/3-class on his camera, expect somewhere above chance but unreliable; I cannot give a number without invention. Treat as a baseline to beat.
- Data: 0 labelled images for inference; ~30 for evaluation.
- Runs on: Nitro yes (ViT-B/16 is tiny, <1 GB VRAM). ESP32: no (needs ~100M+ params and float matmul; ESP32-S3 can only capture/upload). UNVERIFIED claim about exact ESP32 limits; offload to Nitro.
- Effort: 0.5 day.
- Licence: OpenCLIP repo licence not stated on the page I opened (links to LICENSE file); I believe MIT but UNVERIFIED. https://github.com/mlfoundations/open_clip . SigLIP weights licence UNVERIFIED.
- Evidence: B (other data).
- Failure modes: prompt sensitivity (abstract in item 2: prompt engineering moved 10% to 32%); white mycelium vs white mold are near-identical texts and visually similar -> likely false alarms (D, speculation); no calibrated threshold; confident output on out-of-distribution lighting changes.

### A2. CLIP/SigLIP image embeddings + linear probe / logistic regression on 5-50 own images
- Expected accuracy: closest numbers: 16-shot/class CLIP-based on PlantDoc 41-59% (30+ classes), PlantVillage up to 85% (source 3); YOLO11 with 10 imgs/class 77.3% on varied agri data (source 6). For his fixed camera, within-camera few-shot should be far better than those cross-dataset figures, but no measurement exists. UNVERIFIED expectation.
- Data: 5-50 labelled per class from his camera, across lighting/time of day/flush stages.
- Runs on: Nitro yes; embedding of a 224px frame takes well under a second on 3060 (UNVERIFIED timing). ESP32: no, but ESP32 uploads JPEG, Nitro classifies.
- Effort: 1-2 days including a held-out split by DATE (not random frame split, or you leak near-duplicate frames).
- Licence: as A1; scikit-learn BSD (general knowledge, not opened).
- Evidence: B.
- Failure modes: near-duplicate frames inflate CV; drift when camera lens fogs or lights change; class "healthy white mycelium" vs "early mold" has tiny pixel difference (D).

### A3. DINOv2 (or DINOv3) embeddings + prototype / kNN / logistic regression
- Expected accuracy: no relevant disease number. DINOv2 linear probe collapses cross-dataset like CNNs (source 9), so only useful with same-camera prototypes. ImageNet linear eval 81.1% (ViT-S/14) to 87.1% (ViT-g/14 reg) per repo, irrelevant to mold.
- Data: 5-50 images/class from his camera; can also do anomaly detection (distance from healthy-only prototypes) with healthy images only, which suits a rare-event problem. Anomaly variant is my suggestion (D), not tested by any opened source.
- Runs on: Nitro yes (ViT-S/14 21M, ViT-B/14 86M, L/14 300M all fit 6GB at fp16). ESP32: no. https://github.com/facebookresearch/dinov2
- Effort: 1-2 days.
- Licence: DINOv2 code and weights Apache-2.0 (verified at repo). DINOv3: "DINOv3 License", weights gated by access request, terms not summarised on the page (UNVERIFIED commercial terms). https://github.com/facebookresearch/dinov3 . Prefer DINOv2 for simplicity.
- Evidence: B (other data; one rice cross-dataset paper plus mould-colony few-shot detection).
- Failure modes: patch features sensitive to condensation, lighting, camera position shifts; healthy white mycelium growth changes over time and looks "anomalous" to a healthy-only baseline -> false alarms unless growth stages are in the healthy set.

### A4. Plant-specific CLIP (SCOLD / BioCLIP) as backbone
- Expected accuracy: avg 34.80% zero-shot OOD (SCOLD) vs 31.70% CLIP (source 4): marginal gain; leaf images only, not substrate/mycelium. Likely little advantage for mushrooms (D).
- Data/hardware: same as A2; 171M params fits Nitro. Licence metadata CC BY-SA 4.0 (from PDF metadata only). Effort 1 day on top of A2. Evidence B. Failure: trained on leaves, domain mismatch with mycelium.

### A5. Local VLM via Ollama, zero-shot judge on every frame
Models verified on Ollama pages:
- qwen2.5vl:3b 3.2 GB, qwen2.5vl:7b 6.0 GB (needs Ollama 0.7.0), https://ollama.com/library/qwen2.5vl
- gemma3:4b 3.4 GB (vision), gemma3:12b 8.2 GB, https://ollama.com/library/gemma3
- moondream 1.8B 1.7 GB, 2K context, page warns it can give incorrect info, https://ollama.com/library/moondream
- Fit on 6GB: 3B/4B/1.8B comfortably; qwen2.5vl:7b at 6.0 GB download will not fully fit in 6 GB VRAM with KV cache and image tokens, so expect CPU spill and slowness (D, inference from sizes). 12B no.
- PaliGemma and LLaVA: not opened; UNVERIFIED.
- Expected accuracy: open-weight VLMs zero-shot 54.9% MCQ / 35.6% open-ended on agri tasks (source 6); 63-75.5% for healthy vs one disease on tomato (source 7). Both worse than 10-shot trained small CNN/YOLO (77.3%). Small (3-4B) models likely worse than those larger ones (D).
- Data: 0 for inference; evaluation ~30+.
- Runs on: Nitro yes (3B/4B), ESP32 no.
- Effort: 1 day to prompt + script via Ollama HTTP API.
- Licence: Qwen2.5-VL repo listed Apache-2.0 but per-size terms not stated on the page I opened; HF 3B card shows no licence field. Per-size licence UNVERIFIED (I recall the 3B/72B use the Qwen licence; UNVERIFIED). Gemma: "Gemma Terms of Use" (page links to it, terms not read). Moondream: not stated on Ollama page.
- Evidence: B.
- Failure modes (sourced): hallucinated disease on healthy leaves and missed disease (source 7); rarely says "none of the above" (source 6); over-flagging critical risk (Qwen, source 8); different prompt wording changes answers (source 6: open-ended vs MC differ by 12-28 points). Speculative (D): will call white mycelium "mold", will call primordia/pins "contamination", non-deterministic across runs unless temperature=0.

### A6. VLM few-shot (in-context) with 1-2 reference images from his camera
- Expected accuracy: Gemma 63->86.8% on tomato healthy vs bacterial spot with one reference per class; MiniCPM only to 68.3% (source 7). Gain is model-dependent.
- Data: 1-3 reference images per class. Runs on Nitro only for models that accept multiple images (gemma3:4b does; multi-image reliability in Ollama UNVERIFIED). Context cost: each image consumes many tokens (UNVERIFIED count).
- Effort: 1 day. Evidence B. Failure: model copies the reference label, position bias; pick reference frames carefully.

### A7. Hosted VLM judging ONLY flagged frames (second-stage verifier)
- Design: cheap local filter (A2/A3 or a threshold on colour/green-pixel change) flags frames; hosted VLM (Claude, Gemini, GPT-4o) confirms/explains.
- Expected accuracy: closed models best in benchmarks: GPT-4o 92.5% HDC, 85.3% disease ID on LeafBench (source 5); Gemini 2.5 Pro 88.3%/78.5%; Gemini-3 Pro ~62% average over 27 agri datasets zero-shot MCQ (snippet from search; abstract page not opened: UNVERIFIED, https://arxiv.org/pdf/2602.13662 summarised via the HTML page for LeafBench only). Both clean-photo benchmarks, not mushrooms. Arbiter use case supported by source 8 (+4.6 points on PlantDoc, only where models disagree).
- Data: none; API cost per call UNVERIFIED (prices not checked; do not assume).
- Runs on: Nitro as the client; ESP32 no (could POST JPEG). Needs internet; sends chamber images to a third party (privacy: his own images, low risk, but he should decide).
- Effort: 1 day.
- Licence: API terms, not checked.
- Evidence: B.
- Failure modes: GPT-5 labelled severely damaged soybean leaves "healthy" (source 7 search snippet; paper page did not repeat it, so UNVERIFIED); costs on frequent flags; latency; non-reproducible; still prone to calling white mycelium mold (D).

## 2. Cross-cutting findings for Marven's problem

- Cross-camera failure (AUC 0.62) is the same phenomenon as in sources 3 and 9: a bigger/pretrained backbone does not fix domain shift; same-domain labelled examples do (source 6: 10 imgs/class beat all VLMs).
- Zero-shot text prompting is the weakest option on evidence. It is useful only as a free baseline and as a cheap labelling aid (pre-sort frames for him to confirm).
- Anything using his camera's own images (A2, A3, A6) has the best chance, but no source measures it for mushrooms. The only way to learn his number is the experiment below.
- "Healthy white mycelium" and "pins" are the predicted false-alarm classes. No source tests this (D). Include them as explicit classes in the experiment, not as "healthy".
- Fixed camera helps: change detection against the same view (frame differencing / DINOv2 patch-feature distance from the chamber's own earlier frames) sidesteps cross-domain issues. This is my suggestion (D); no opened source evaluates it.
- ESP32: none of the approaches run on it. Its role is capture + upload (or a trivial colour-threshold pre-filter, D). UNVERIFIED specifics.

## 3. Concrete cheap experiment with 30 of his own photos (about half a day)

Setup (no training infrastructure, runs on Nitro):
1. Collect 30 frames from the fixed camera, spread across at least 3 different days and lighting times. Label each by hand into 4 classes: healthy-mycelium (white growth), pins/fruiting, mold (green/other contaminant), empty/other. Aim for 10 healthy-mycelium, 5 pins, 10 mold, 5 other; if mold is rarer, use what exists and say so.
2. Split BY DAY: all frames from one day (or the 10 most recent) = test; the rest = train. Never random-split frames from the same day.
3. Run these four arms and record per-class precision/recall plus a confusion matrix (especially healthy-mycelium -> mold):
   a. OpenCLIP ViT-B/16 zero-shot with 3 prompt wordings per class; report the spread across wordings (prompt sensitivity).
   b. OpenCLIP image embeddings + logistic regression, trained on the train days only.
   c. DINOv2 ViT-S/14 or B/14 embeddings + same logistic regression, and a kNN prototype variant (mean of train embeddings per class).
   d. Ollama gemma3:4b and qwen2.5vl:3b, temperature 0, same fixed prompt, constrained answer (one of the 4 labels + "uncertain"), run each image twice to measure non-determinism.
4. Decision rule (set before looking at results): a method is worth pursuing only if it beats the cross-dataset-trained model's behaviour on his own test frames AND keeps healthy-mycelium false-alarm rate low (e.g. below 10-20%; choose his tolerance). With only ~10 test images, 95% CI is wide (e.g. 8/10 correct is roughly 44-97% by Clopper-Pearson; standard stats, not from a source), so treat this as a go/no-go screen, not a measurement.
5. Optional 5th arm: send only the frames flagged "mold" by the best local arm to a hosted VLM and see if it removes the false alarms.
6. Expected outcome (D, not evidence): arms b/c beat arm a; VLMs over-flag white mycelium. If b/c fail, collect 100+ own-camera images before investing further.

## 4. Summary and recommendation (5 lines)

1. Zero-shot (CLIP/VLM) is weak in every opened benchmark (CLIP 8-36% on many-class plant sets; open VLMs 35-55% on 372 agri datasets) and no source covers mushrooms.
2. Ten labelled images/class from the target domain beat all tested VLMs (77.3% vs 54.9%), and DINOv2 probes still collapse cross-dataset, so use his own camera's images.
3. Best first bet: DINOv2 (Apache-2.0) and OpenCLIP embeddings + logistic regression/kNN on 30-100 of his own frames, split by day, on the Nitro; ESP32 only captures and uploads.
4. Use a local VLM (gemma3:4b / qwen2.5vl:3b) or a hosted VLM only as a second-stage verifier on flagged frames; expect false alarms on white mycelium and pins, so make those explicit classes.
5. Run the 30-photo experiment in section 3 before building anything; no number in this report is a prediction for his chamber.
