# 02 Open-data repository search: cultivated mushroom disease/contamination and healthy images

Search date: 2026-12-18. Read-only: APIs and web search only, nothing downloaded.

## Main table (relevant candidates)

| Dataset name | URL | Licence | Classes | Image count | Relevance | Size | Download method / login | Notes |
|---|---|---|---|---|---|---|---|---|
| Comprehensive Image Dataset of Agaricus bisporus Diseases Under Controlled Illumination Conditions | https://zenodo.org/records/20260929 | cc-by-4.0 (Zenodo record metadata) | healthy, bacterial blotch, cobweb, dry bubble, wet bubble | 9,403 images, 912x912 px (per record description) | yes | 124,437,044 bytes (.rar, single file) | Anonymous. Direct file: https://zenodo.org/api/records/20260929/files/<name>.rar/content (HEAD returned 200) | Best match. Agaricus bisporus, all five target classes, real photos taken in a portable imaging cabin under white, mixed (white+UV) and UV light. Note the file is a .rar, so extraction needs unrar. Not yet verified by opening the archive. Green mold, Trichoderma, black mold and oyster/shiitake are not in the description. |
| Mushroom Disease Dataset (Healthy, Single Infected & Mixed Infected) | https://data.mendeley.com/datasets/jrbx34k77g (v2) ; /1 (v1) | Not verified: Mendeley API returned 502 during this search | healthy, single-infected, mixed-infected; infections are green mold / black mold (per search snippets) | v2: 761 (299 healthy, 147 single, 315 mixed); v1: 680 (299 healthy, 72 single, 309 mixed) | yes (already known) | not checked | Public download, no login (assumed from prior notes, not re-checked) | Bangladesh cultivation bags, not Agaricus. Covers green and black mold only. No cobweb, dry bubble or bacterial blotch. Counts differ between versions. |
| Mushroom Disease and Species Multi Transformation (Kaggle, shuvokumarbasak2030) | https://www.kaggle.com/datasets/shuvokumarbasak2030/mushroom-disease-and-species-multi-transformation | MIT (Kaggle metadata) | Disease and species, classes not checked | not checked | maybe | 24,394,514,547 bytes (about 24 GB) | Kaggle account plus API token needed (general Kaggle rule, not tested here) | Very large. Likely augmented or transformed copies, so check for duplicates before use. Not checked. |
| Augmented Mushroom Disease Dataset (Kaggle, bmismailrahman) | https://www.kaggle.com/datasets/bmismailrahman/augmented-mushroom-disease-dataset | Unknown (Kaggle metadata "Unknown") | not checked | not checked | maybe | 75,074,278 bytes | Kaggle login plus API token (not tested) | Augmented data, so check for duplicates against the Mendeley set. Licence unknown: treat as unclear. |
| Mushroom_Disease_Aug Image Dataset (Kaggle, sarveshkumarpal) | https://www.kaggle.com/datasets/sarveshkumarpal/mushroom-disease-aug-image-dataset | Unknown (Kaggle metadata "Unknown") | not checked | not checked | maybe | 319,461,396 bytes | Kaggle login plus API token (not tested) | Image dataset titled as mushroom disease. Classes unchecked. Licence unclear. |
| Pre-symptomatic mushroom disease detection ... Supporting Dataset (Dry bubble, Agaricus) | https://zenodo.org/records/25096214 | cc-by-4.0 | dry bubble (Lecanicillium fungicola) inoculation stages | not an image set | maybe | 0 files listed in API | Anonymous | Tray-level hyperspectral and thermal feature tables plus code, not RGB photos. Use only if the project needs multispectral data. |
| Data and code for: Annotation-free severity scoring of dry bubble disease with a frozen foundation model | https://zenodo.org/records/24116201 | cc-by-4.0 | dry bubble severity | not checked | maybe | 0 files listed in API | Anonymous | Probably derived features and code. Not checked. |
| DB-Grade: frozen severity parameters, feature tables and reference inference code for dry bubble grading | https://zenodo.org/records/21752359 | cc-by-4.0 | dry bubble grading | not checked | maybe | 0 files listed | Anonymous | Parameters and features, not raw images. Probably low value for training. |
| Mushroom Computer Vision / contamination (Roboflow Universe, workspace "mushroom", Contamination Detection) | https://universe.roboflow.com/mushroom/contamination-detection | Not verified (Roboflow page returns 403 to curl) | healthy vs contaminated (per search snippet) | about 4,763 (per search snippet, not verified) | maybe | not checked | Roboflow export needs a free account and API key for programmatic download (general Roboflow rule, not tested) | Contamination focus, but the snippet does not say which mould. Check before use. |
| mushroom_disease2 (Roboflow, workspace ca) | https://universe.roboflow.com/ca/mushroom_disease2 | CC BY 4.0 (per search snippet) | not described | not checked | maybe | not checked | Roboflow account and API key (general rule, untested) | Description unpublished, so contents unknown. |
| Mushroom disease Detection (Roboflow, vasanth-l-m) | https://universe.roboflow.com/vasanth-l-m/mushroom-disease-detection-muua7 | not checked | Affected, Healthy, Healthy-Affected | not checked | maybe | not checked | Roboflow account and API key (untested) | Object detection. Snippet shows very weak metrics (mAP 20.3%), so treat as a low-quality baseline. |

Article-linked dataset (not an open repository, but relevant):
- Albayrak, Golcuk and Aktas, "Comprehensive Dataset for Image-Based Disease Classification in Agaricus bisporus", Journal of Fungus (Mantar Dergisi), 2024, DOI 10.30708/mantar.1452976. Snippet reports 3,195 images (2,464 infected, 731 healthy). The Zenodo 20260929 record appears to be the same dataset, with the same counts and classes. Source: https://dergipark.org.tr/tr/pub/mantar/article/1452976 . Treat as the same data as the Zenodo record unless proven otherwise.

## Rejected (one line each)

- Figshare article search (POST api.figshare.com/v2/articles/search, terms: mushroom disease images, trichoderma mushroom, agaricus image dataset, mushroom contamination): no relevant image datasets; results were unrelated.
- Dataverse (dataverse.harvard.edu, mushroom disease and mushroom images): hits were unrelated or unlabelled ("ID 205" etc., no titles, not examined).
- Dryad (search "mushroom disease"): one hit, Intraspecific genome SNP frequencies, no images.
- OSF (api.osf.io, filter title mushroom): request failed (no response captured), not retried.
- Zenodo other hits (Pleurotus Mushroom Dataset 15467287, 991 MB, cc-by-4.0, not checked; SpectroFood Mushroom 10302438, 10 GB, spectroscopy not photos; Blue Mushroom LED art; Mushroom Extracts; Edible mushroom review; fractal images): not relevant or not images of diseased cultivated mushrooms. Pleurotus Mushroom Dataset is possibly worth a check for healthy oyster images.
- Zenodo 6588925, Review on the Fungal Diseases of Mushroom: review article, no images.
- Zenodo 14006967, Casing soil as a possible source of green mold contamination: a paper, not checked for a dataset.
- Zenodo 21547079, Biofungicidal Potential of Pisonia Alba against Trichoderma: a paper, not checked for images.
- Zenodo 21914471, colour spaces for squeezenet on agaricus disease images: a paper, not checked for a dataset.
- Mendeley API (data.mendeley.com/api/datasets?q=...): returned 502. Dataset page reachable via web search only.
- Data in Brief: no Agaricus disease image article found. The Dec 2024 oyster dataset (555 raw images, about 16,000 annotated) was seen in search but was not checked for disease classes, so it is a possible lead for oyster healthy and diseased images.
- Kaggle search via API worked (no auth needed for search). Other Kaggle hits (mushroomDiseaseGrowthLevel, 64 KB, environmental variables, not images) were rejected.
- Roboflow Universe search page returns 403 to curl, so it was checked only through web search.

## Caveats
- The Mendeley licence could not be read (API 502). Quote the licence from the dataset page before use.
- Kaggle and Roboflow licence fields show "Unknown" or are unverified for most entries.
- No archive was opened and no images were downloaded. Image counts and class labels for the Kaggle and Roboflow entries are unverified.
- Green mold, Trichoderma and cobweb coverage is thin across all open repositories found. The Zenodo 20260929 set is the only open repository found that covers all five target disease classes on Agaricus.
