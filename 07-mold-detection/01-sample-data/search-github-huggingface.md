# Mushroom mold / contamination image datasets: GitHub and Hugging Face search

Searched 2026-12-16/17. Read-only. Pages opened and HF/GitHub public search APIs queried. Nothing downloaded, no login, no tokens. Image content itself was NOT viewed for any record (only metadata/README/file listings), so "image type" is inferred from README text and file sizes where stated.

## Bottom line
Only ONE public, openly licensed, directly downloadable mushroom-mold image set exists on GitHub/HF, and it is weak for the FYP: HF `sangeetha-s-ads/Trcihoderma-Disease-Oyster-Mushroom-Dataset` (291 JPGs, Apache-2.0, Trichoderma only, no healthy class, no labels/folders). The best-fit dataset found (healthy vs green/black mold on cultivation bags, 761 images, CC BY 4.0) is on Mendeley Data, not GitHub/HF. No cobweb mold (Cladobotryum) dataset found anywhere in scope. No dataset of top-down bed photos at 640x480 found.

## Candidates (verified by opening the page)

### 1. HF dataset: sangeetha-s-ads/Trcihoderma-Disease-Oyster-Mushroom-Dataset (spelling "Trcihoderma" is the real repo name)
- Link: https://huggingface.co/datasets/sangeetha-s-ads/Trcihoderma-Disease-Oyster-Mushroom-Dataset
- Platform: Hugging Face. Licence: Apache-2.0 (stated on card).
- Images: 291 JPG (file listing: 291 .jpg + README + .gitattributes, all in repo root, no subfolders). Total 741 MB.
- Classes/labels: none. Card says only "images of Trichoderma ... collected from farms in and around Coimbatore". No folder labels, so presumably all "Trichoderma/infected"; no healthy class stated. (Inference, not confirmed by viewing images.)
- Image type: phone camera files (IMG2023051914xxxx.jpg, taken 19 May 2023). Widths ~1.08k to 4.1k px; file sizes 0.6 to 3.9 MB. Probably close-ups/bag shots, unverified.
- Source paper: "Automated Real-Time Infection Detection in Oyster Mushroom Using Smart Farming System", IConSCEPT 2024, doi 10.1109/IConSCEPT61884.2024.10627894.
- Fit: PARTIAL to POOR. Real Trichoderma on real oyster cultivation, openly licensed, usable as a "what green mold looks like" reference and for colour-range sampling. But no healthy contrast, no labels, high-res phone photos (need downscale to 640x480), likely not top-down on a bed. Fine for sampling green-mold RGB/HSV ranges, not for a validated test set.

### 2. HF dataset: shivamchoughule1/Trcihoderma-Disease-Oyster-Mushroom-Dataset
- Link: https://huggingface.co/datasets/shivamchoughule1/Trcihoderma-Disease-Oyster-Mushroom-Dataset
- Duplicate of #1 (card says duplicated from sangeetha-s-ads). Apache-2.0, 741 MB, gated (needs HF account + accept terms). Skip; use #1.

### 3. GitHub: lonlonago/Healthy-and-Diseased-Mushroom-Detection-Dataset-with-VOC-YOLO-Format-785-Images-in-5-Categories
- Link: https://github.com/lonlonago/Healthy-and-Diseased-Mushroom-Detection-Dataset-with-VOC-YOLO-Format-785-Images-in-5-Categories
- Platform: GitHub. Licence: not stated.
- README: 785 JPG, 512x512, VOC XML + YOLO TXT. Classes: Stage 1/2/3 Health (493/22/60 boxes), Green Mold (98), Mite (112).
- IMPORTANT: repo contains only previews + README. Full data is sold ($89 via Stripe link, then email). Not free/open, no licence, source of images not named. I did not follow the payment link.
- Fit: GOOD on paper (healthy + green mold, bounding boxes), but paid, unlicensed, unknown provenance and 512x512 crops. Not recommended as a thesis data source (can't cite/redistribute cleanly). Preview images in the repo may be viewable for illustration only.

### 4. GitHub: susmitagoswami009/Mushroom-Disease-Classification-and-Ordinal-Contamination-Grading-System-
- Link: https://github.com/susmitagoswami009/Mushroom-Disease-Classification-and-Ordinal-Contamination-Grading-System-
- Code only; raw dataset gitignored/not in repo. Licence: not stated.
- README states the dataset used: "Mushroom Disease Dataset (Healthy, Single Infected & Mixed Infected)", Mushroom Development Institute, Savar, Dhaka; 761 images (299 healthy / 147 single infected / 315 mixed infected), iPhone 11 Pro Max, April 2025; 70/15/15 split, augmented to ~2,400. No URL given in README, but it is the Mendeley set below.
- Fit: pointer only (no data). Useful as reference for a grading pipeline.

### 5. GitHub: dyo-ed/shroomify
- Link: https://github.com/dyo-ed/shroomify
- Binary clean vs contaminated fruiting-bag classifier (neural net) app. README mentions no dataset, counts or licence; a `model training` folder exists but contents not visible to me. Licence: not stated. Unverified whether data is included. Fit: unknown; worth a manual look at the model training folder.

### 6. GitHub: AnyoBell/mycelium-ais
- Link: https://github.com/AnyoBell/mycelium-ais
- Personal immune-inspired anomaly detector; plan is photos of one oyster jar, labels `healthy` / `anomaly`, a few dozen samples, collection started 7 Dec 2026. Repo has only README; no data. Licence not stated. Fit: no data, but the "healthy-only self set + anomaly" approach is conceptually similar to a colour-baseline detector.

### 7. GitHub: maverick840/Mushroom-IoT-Monitor
- Link: https://github.com/maverick840/Mushroom-IoT-Monitor
- ESP32 + YOLO contamination detection. Classes: healthy_mycelium, trichoderma, primordium, black_contaminant, metabolites, orange_mold. Dataset NOT included ("proprietary datasets remain private"). Built from a "public Roboflow dataset of mushroom cultivation diseases" (not named) plus own ESP32 chamber images. Licence not stated. Fit: no data; class list is a useful template. Roboflow is outside the requested scope and was not verified by me.

### 8. GitHub: BE-Project26/Mycoshield
- Link: https://github.com/BE-Project26/Mycoshield
- README only, no data, no classes, no licence. Fit: none.

### 9. HF model (not dataset): rahulbarman/oyster-mushroom-disease-classifier
- Link: https://huggingface.co/rahulbarman/oyster-mushroom-disease-classifier
- MIT. Empty README: no classes, training data, or dataset link stated. Fit: none for data; unknown weights. A sibling `rahulbarman/oyster-mushroom-stage-detection` exists (unopened).

### 10. HF dataset: CHooice/contamination-detection-dataset
- Link: https://huggingface.co/datasets/CHooice/contamination-detection-dataset
- 99 rows, 16.6 MB, image+text imagefolder, no card, no licence, viewer errors. Cannot tell what is contaminated (not shown to be mushroom-related). Fit: unverified, probably irrelevant.

## Seen, but not relevant to mold (verified by opening/listing)
- HF `Project-AgML/oyster_mushroom_maturity_detection` (CC-BY-4.0, object detection, <1K images): maturity, not contamination. Healthy oyster fruiting only; marginal as a "healthy" colour reference. Card not opened by me beyond the search listing.
- HF `Racso777/Mushroom_Dataset`, `zkdeng/mushroom_50`, `echodict/mushroom`, `ShivRamSaud/mushroom-net`: wild-mushroom species/identification images. Not cultivation, no mold.
- GitHub `M18K` (button mushroom RGB-D detection/pose): appeared in a web search, repo not opened by me; button-mushroom growth/detection only, not contamination.
- HF `AdarshDS/mold-reference-images` (imagefolder, <1K) and `AdwolfCzar/recortados_mold` (image+text, 10K-100K): names only, pages not opened; likely unrelated (could be building/surface mold or other). Unverified.
- GitHub repos Mushroom-Contamination-Detector (elie-star), Mushroom-classification-and-contamination-ditection (sumayaraman), chasinrukup/mushroom-farm-digital-twin, Pavithra-Elamurugan/Mushroom-Classification-and-Diseases-Detection, BE/IoT farm projects: seen only in search-result listings (names/descriptions, no licence); not opened, so data content unverified. All showed "no licence" in the listing.

## Searches that returned nothing
- HF datasets for "trichoderma" (0 results), "mycelium" (only LLM benchmarks), "contamination" (only LLM-benchmark contamination, water/soil tables), "mushroom" (67 results; only the Trichoderma pair is mold-related).
- GitHub repos for cobweb / cladobotryum / trichoderma mushroom: nothing relevant. "oyster mushroom bag contaminat": 0 repos.
- No dataset anywhere in scope covers cobweb mold, compost/casing beds, or labelled top-down bed photos.

## Related find outside scope (best fit, for reference)
Mendeley Data, "Mushroom Disease Dataset (Healthy, Single Infected & Mixed Infected)", https://data.mendeley.com/datasets/jrbx34k77g/2 , DOI 10.17632/jrbx34k77g.2, CC BY 4.0. 761 photos of cultivation bags: 299 healthy, 147 single-infected, 315 mixed-infected (green mold, black mold, or both). iPhone 11 Pro Max, converted HEIC to JPG, resolution "high" (no pixel size stated). Version 1 of the same record (https://data.mendeley.com/datasets/jrbx34k77g/1) was titled "Healthy, Black Mold & Green Mold" (80 images fewer: 680 in v1). Not on GitHub/HF (only referenced by the GitHub repo in #4). Fit for grid-cell RGB: GOOD-PARTIAL (explicit healthy vs green/black mold contrast, openly licensed, image-level labels only; bags viewed in close-up, not top-down bed; labelled by infection level, not by region, so grid-cell ground truth needs your own annotation; must downscale to 640x480). Image content not viewed by me.

## Fit summary for 640x480 top-down grid-cell RGB analysis
- None of the in-scope datasets matches top-down bed geometry, 640x480, or has per-region masks. Expect to take only colour statistics (green/white/black HSV ranges) from them and to capture your own validation images.
- Practical plan: (a) use HF Trichoderma set (#1) for green-mold colour sampling, (b) use Mendeley set for healthy vs mold contrast and image-level evaluation, (c) shoot your own top-down photos with a controlled light for the real test set.
