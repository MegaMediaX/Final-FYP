# Literature search: image / colour-based mold detection in mushroom cultivation

Searched 2026-12-16 (read-only web search; nothing downloaded). "VERIFIED" = I opened the page. "UNVERIFIED" = only seen in a search snippet.

## Bottom line
Very little exists for the exact use case (top-down RGB, bed/compost, green mold or cobweb, growth-over-time per cell, no NN).
- No paper found publishes colour thresholds for green mold on brown compost or white cobweb on white mycelium.
- Almost all image work is deep-learning classification of fruiting bodies or bagged substrate. The one colour-feature paper (HSV histograms) is on petri dishes.
- Only one public dataset found (bags, green/black mold, 761 images). Cobweb datasets are not public.
- Conclusion: the grid-cell growth-rate approach is novel relative to what I found. Thresholds must be derived from your own photos.

## Sources

### 1. Mendeley dataset: Mushroom Disease Dataset (Healthy, Single Infected, Mixed Infected) - VERIFIED
- Authors: Mazumdar, Shawon, Debnath, Abdullah; v2 published 30 Jun 2025 (v1 had 680 images and different class names: Healthy / Black Mold / Green Mold).
- Link: https://data.mendeley.com/datasets/jrbx34k77g (DOI 10.17632/jrbx34k77g.2)
- Open access, licence CC BY 4.0 (stated on page). No related paper listed.
- Content: photos of cultivation bags at the Mushroom Development Institute, Savar, Bangladesh. iPhone 11 Pro Max, HEIC converted to JPG. 299 healthy, 147 single infected, 315 mixed infected (761 total). Mold is green and/or black.
- Colour features: none (dataset only).
- Relevance: the only openly licensed green-mold image set found. Single time point, bags not beds, and not top-down, so it is good for sanity-checking a "green pixel" rule. It cannot test growth rate.

### 2. Albayrak et al. 2025, "Classification and Analysis of Agaricus bisporus Diseases with Pre-Trained Deep Learning Models", Agronomy 15(1):226 - VERIFIED
- Link: https://mdpi.com/2073-4395/15/1/226 (MDPI, open access)
- Benchmarks 20 pre-trained CNNs on 3,195 images. Classes: healthy 731, bacterial blotch 576, dry bubble 665, cobweb 664, wet bubble 559. Green mold is not a class.
- Dataset NOT public ("privacy and confidentiality"; contact corresponding author). No licence stated.
- Colour: no colour features. Colour handled only by controlled acquisition (uniform white light, diffusers, matte black felt background, camera auto-corrections off).
- Relevance: supports a fixed-lighting capture protocol. The images are of mushrooms, not beds, so little transfer for cobweb on mycelium.

### 3. Albayrak, Golcuk, Aktas 2024, "Comprehensive Dataset for Image-Based Disease Classification in Agaricus bisporus", Mantar Dergisi 15(1):29-42 - VERIFIED
- Link: https://dergipark.org.tr/en/pub/mantar/issue/84283/1452976 (DOI 10.30708/mantar.1452976). Article CC BY 4.0.
- About 7,250 diseased and 1,800 healthy images, each mushroom shot under 3 lighting conditions, from a portable imaging rig. Page names no classes and gives no classifier results.
- No download link or dataset licence found on the page (UNVERIFIED whether a link exists inside the PDF). Possibly the data source behind #2.
- Relevance: low-moderate. Useful only if the authors share data; ask them.

### 4. Yacharam and Chandra Sekhar 2023, "Semantic segmentation of diseases in mushrooms using Enhanced Random Forest", Machine Graphics & Vision 32(2):129-146 - VERIFIED (abstract page only)
- Link: https://mgv.sggw.edu.pl/article/view/4978 (DOI 10.22630/MGV.2023.32.2.7). Open-access status not stated on the page I read.
- Targets dry bubble, wet bubble, cobweb, bacterial blotches, mites. Random Forest pixel segmentation on filter features (Gabor, Canny, Sobel, Scharr, Prewitt, Gaussian, median, variance and others), with feature selection by mean-variance threshold and Pearson correlation. Reports beating SVM, Naive Bayes, K-means and ROI methods. Says deep learning was skipped because diseased images are scarce.
- Colour thresholds: none given. Features are mostly texture/edge, not colour. No dataset link.
- Relevance: best non-NN precedent, and supports your point that data scarcity is the norm. A 2020 earlier "multi-threshold" paper by the same authors is mentioned in a search summary only (UNVERIFIED, not opened); try to find it, as it is the closest to a colour-threshold method.

### 5. Jareanpon et al. 2024, "Developing an Intelligent Farm System" (Sajor-caju mushroom, Trichoderma harzianum green mold), Current Applied Science and Technology 24(1) - UNVERIFIED (full text fetch returned HTTP 500; details are from search snippets only)
- Link: https://cast.kmitl.ac.th/api/files/file/P3-(Vol24_No1)EM-00112-255708%20Developing%20an%20Intelligent%20Farm%20System-final%20proof-DOI-HC-OF-(24-10-2023).pdf (appears open access)
- Snippet: imaging robot plus deep-learning image model plus notifications, inspecting twice daily; reported 94.35% precision, 89.47% F1 (n=13,500). Snippet says early detection within about 12 h matters.
- Colour thresholds, camera setup and dataset availability: not seen. Check the PDF yourself.
- Relevance: closest system-level precedent (repeated imaging for green mold), but NN-based.

### 6. Automating Mushroom Culture Classification: A Machine Learning Approach, IJACSA 15(4) (SAI) - UNVERIFIED (snippet only)
- Link: https://ftp.saiconference.com/Downloads/Volume15No4/Paper_54-Automating_Mushroom_Culture_Classification.pdf (also https://ir.unimas.my/id/eprint/44674/)
- Uses HSV colour-histogram profile to predict growth and contamination of mycelium cultures (petri dishes). Snippet reports about 92% growth and 98% contamination accuracy.
- Thresholds, dataset: not seen.
- Relevance: the only colour-histogram-based contamination work I found. Read it for the HSV feature design. Setting differs (petri dish, not a bed).

### 7. Cobweb hyperspectral study, Acta Alimentaria, 2014 - UNVERIFIED (snippet only; authors and exact title not captured)
- Found via core.ac.uk search result (https://core.ac.uk/download/83549471.pdf, not opened).
- Cobweb-infected button mushroom caps differ spectrally from healthy ones even early. Concerns caps, not compost. Hyperspectral, so not reproducible with RGB.

### 8. AHDB (Horticulture) page, "Symptoms and biology of Trichoderma aggressivum in mushrooms" - VERIFIED (grower guidance, not a paper)
- Link: https://horticulture.ahdb.org.uk/knowledge-library/symptoms-and-biology-of-trichoderma-aggressivum-in-mushrooms
- Early stage is whitish mycelium that is hard to identify. Dark green sporulating patches appear within roughly 3-5 days. Slight compost temperature rise and smell can precede visible signs. In Phase 3 tunnels there may be no visible signs at all.
- Relevance: key biological constraint. Green appears late, so a green-pixel threshold detects only the sporulation stage. Early detection needs the growth/texture/brightness-change cue you plan, and even that may fail on pre-sporulation white growth.

### 9. Non-imaging early-detection work (context only)
- Molecular review (2023): https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9953464/ (open access, PMC; snippet only).
- LAMP + gold nanoparticle colorimetric assay for Trichoderma in A. bisporus substrate (2024): https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11226595/ (snippet only).
- Compost volatiles for early green mould detection: https://core.ac.uk/works/17473091 (snippet only).
- Penn State Extension, green mold: https://extension.psu.edu/green-mold-of-mushrooms (snippet only).
- Relevance: justification that vision alone is limited for early detection (good for your limitations section).

### 10. Checked and rejected
- OMC-YOLO, Horticulturae 10(7):742 (https://www.mdpi.com/2311-7524/10/7/742, VERIFIED): oyster grading only, no contamination; data on request; CC BY 4.0.
- M18K RGB-D mushroom dataset (https://arxiv.org/abs/2407.11275, snippet only): detection/segmentation of mushrooms, not disease.

## Colour thresholds / features: what the literature gives
- No source found states numeric RGB/HSV/Lab thresholds for green mold on brown compost or cobweb on white mycelium.
- Feature types seen: HSV histograms (#6), texture/edge filters with Random Forest (#4), CNN features (#2, #5).
- A USPTO harvesting patent (snippet only, UNVERIFIED) notes white and brown mushrooms need separate HSV segmentation parameters, which supports per-setup calibration.

## My own suggestions (not from the papers; treat as hypotheses to test)
- Green mold on brown compost: hue in roughly the green band (OpenCV H about 35-85) with moderate-to-high saturation, versus brown compost at H about 5-25. Excess-green (2G-R-B) or Lab a* strongly negative are simpler alternatives. Tune on your own photos.
- White cobweb on white mycelium: low saturation and high value make colour weak. Better cues are a per-cell rise in brightness or fine-texture variance (local std or edge density) and growth rate over time, as you plan.
- Normalise lighting (fixed light, grey card, auto-exposure and white balance off, as #2 does) and use per-cell change versus a baseline image rather than absolute thresholds.
- Cite #8 to justify why a visible-green-only rule is late.

## Gaps / next steps
- Open #5 and #6 PDFs directly for thresholds and camera setup.
- Look for the 2020 Yacharam multi-threshold paper.
- Email the Selcuk University authors (#2, #3) about data access.
- Search not exhaustive: only a handful of queries; Google Scholar, arXiv and Frontiers were not queried directly.
