# Candidate public datasets for the one-shot blind check (research 2026-12-19)

Method: web search + metadata/listing pages only. No image data downloaded, no code run.
Already used (excluded): Zenodo A. bisporus white-light 4 diseases; Mendeley jrbx34k77g bag healthy/mold
(all versions, 299 healthy / 147 single / 315 mixed); HF Trichoderma set; M18K.
Requirement: >=100 healthy, >=50 diseased, licence allowing research use.

## Headline finding
The public landscape is thin. Only ONE new candidate meets the numeric requirement on paper
(Roboflow "contamination-detection"), and it is unverified and may overlap an already-used set.
Searches on Kaggle, Hugging Face, Zenodo, figshare, Dryad, GitHub returned no cultivated-mushroom
disease sets beyond those excluded. No enoki or shiitake disease image set was found anywhere.

## Candidates (ranked for the blind test)

### 1. Roboflow Universe: mushroom-fjbsy/contamination-detection  (CONDITIONAL, verify first)
- URL: https://universe.roboflow.com/mushroom-fjbsy/contamination-detection (old path /mushroom/contamination-detection redirects)
- Species: not stated. Likely grow bags (the page has no description).
- Classes: Healthy, Contaminated. Per-class counts NOT shown on the overview page (see Images tab).
- Images: 4,619 on current page (9 versions; a search snippet quoted 4,763 for v7). Likely includes augmented copies.
- Setting: unknown; not documented. Updated Mar 2025.
- Licence: CC BY 4.0 (exact, shown on page).
- Access: free browse; download needs a free Roboflow account login. No payment.
- Size: not shown.
- Leak risk: HIGH. Roboflow exports often contain augmented variants of the same photo; may also be derived
  from the Mendeley bag photos (same scenario: healthy vs contaminated bags), which would make it NOT
  independent. Check provenance and dedupe (perceptual hash against the Mendeley set); use only raw/unaugmented images.
- Novelty: unknown. If independent of Mendeley it is a second bag-style set; otherwise useless.

### 2. Albayrak et al., Agaricus bisporus 4-disease farm images (Mantar Dergisi 2024 / MDPI Agronomy 15(1):226, 2025)
- URLs: https://dergipark.org.tr/en/pub/mantar/issue/84283/1452976 ; https://www.mdpi.com/2073-4395/15/1/226
- Species: Agaricus bisporus. Setting: commercial farms in Turkey, portable lightbox, 45 degree diffused white light.
- Counts (MDPI paper): 3,195 images = Healthy 731, Bacterial blotch 576, Dry bubble 665, Cobweb 664, Wet bubble 559.
  Mantar paper: ~7,250 diseased + ~1,800 healthy, 3 lighting conditions (~3,000 per lighting).
- Licence: article CC BY 4.0; dataset licence NOT stated. MDPI data statement: NOT publicly available
  (privacy/confidentiality), contact corresponding author.
- Access: request from author only. Probably the same source as the already-used Zenodo set (white light,
  4 diseases) -> likely NOT independent. Unusable unless the author supplies a different batch.
- Leak risk: same mushrooms photographed under 3 lightings and multiple angles.

### 3. Roboflow: vasanth-l-m/mushroom-disease-detection-muua7
- URL: https://universe.roboflow.com/vasanth-l-m/mushroom-disease-detection-muua7
- Classes: Healthy, Affected, Healthy-Affected (mixed). Images: 56 total (2 versions). Licence CC BY 4.0.
- Too small (<100 healthy), species/setting undocumented, login needed to download. Fails the count requirement.

### 4. Roboflow: esdl/polluted-mushroom-bag
- URL: https://universe.roboflow.com/esdl/polluted-mushroom-bag
- Single class "pollution", 61 images, CC BY 4.0, bag setting, no healthy class. Diseased-only (could only
  supply extra positives; fails the 100-healthy need). Login to download.

### 5. Roboflow: aaf11/mushroom-fdc1u ("Mushroom")
- URL: https://universe.roboflow.com/aaf11/mushroom-fdc1u
- 345 images, classes "0","1","BB","WB" (BB/WB possibly bacterial blotch / wet bubble, unconfirmed), CC BY 4.0,
  no description. Class meaning and counts unverifiable without login. Leak risk from Roboflow augmentation.

## Checked and rejected
- Roboflow ca/mushroom_disease2: page shows 0 images, 0 versions (empty). CC BY 4.0.
- Roboflow mushroom-kqguv/diseases-data-02: 1,329 images, no class list, no description, CC BY 4.0; unusable until classes known.
- Roboflow jb-test-p2wvw/defectedmushrooms: page 404.
- Mendeley dt6d4v33fp "Mushroom Image Dataset (Bangladesh 2024)": 1,860 images, 6 species, no disease labels.
- Duman et al. oyster set (Data in Brief 2024, PMC11617304; Mendeley hf55tkx489): maturity/detection, no disease.
- Zenodo 15467287 Pleurotus (Greece): growth/harvest readiness, no disease.
- Mendeley bsvbtcc348: oyster mycelium on PDA scans, growth only.
- SAI paper "Automating Mushroom Culture Classification": 1,400 P. ostreatus mycelium images, contamination prediction; public release not confirmed.
- ICCS 2026 microscopy (Trichoderma etc., 49 per class): microscopy, too small.
- MobileMold, peanut mold (HF): not mushrooms.

## Recommendation
1. Check candidate 1 first: open its Images tab for class counts and samples, then hash-compare against the
   Mendeley bag set. If independent and raw, use it (CC BY 4.0, cite with the BibTeX on the page).
2. Otherwise email the Albayrak authors for a held-out farm batch (the only genuinely different capture
   setting), or collect own photos. No other public set satisfies >=100 healthy and >=50 diseased.
