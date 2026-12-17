# Public mushroom mold / contamination image datasets: search results

Search date: 2026-12-16. Read-only (WebSearch + WebFetch). Nothing downloaded, no logins.

## Plain summary

- No Kaggle dataset for mushroom contamination was found. The searches never returned a Kaggle page. Not exhaustive: Kaggle search pages cannot be queried through this tool.
- No dataset of top-down mushroom BEDS (compost/casing) with cobweb mold or Trichoderma was found on any platform.
- The only dataset I could open and verify is on Mendeley Data: photos of mushroom cultivation BAGS with green/black mold, plus healthy ones.
- Roboflow Universe has several relevant-looking projects, but every Roboflow page returned HTTP 403 to WebFetch. Everything about them below comes from search-result snippets and is UNVERIFIED. Open them in a browser to check classes, licence and sample images.

## VERIFIED (page opened)

### 1. Mushroom Disease Dataset (Healthy, Single Infected & Mixed Infected), Mendeley Data
- Link: https://data.mendeley.com/datasets/jrbx34k77g/2 (v2, published 30 June 2025). Concept page: https://data.mendeley.com/datasets/jrbx34k77g
- DOI: 10.17632/jrbx34k77g.2. Authors: Mazumdar, Shawon, Debnath, Md Abdullah.
- Platform: Mendeley Data. Licence: CC BY 4.0.
- Images: 761 in v2 (299 healthy, 147 single-infected, 315 mixed-infected). Version 1 (https://data.mendeley.com/datasets/jrbx34k77g/1, titled "Healthy, Black Mold & Green Mold") has 680 images. I did not open v1; its counts come from search snippets and conflict (72 vs 147 single-infected), so treat v1 as unverified.
- Classes: Healthy, Single-infected (green OR black mold), Mixed-infected (both). Image-level labels, no boxes.
- Image type: photos of cultivation bags (Mushroom Development Institute, Savar, Dhaka). Taken as HEIC on an iPhone 11 Pro Max, converted to JPG. The page gives no pixel size ("high-resolution").
- Login to download: not stated. The page shows "Download All" and a Sign In link. Mendeley normally allows anonymous download, but I did not confirm it.
- Fit for grid-cell RGB analysis: PARTIAL, best available. It has healthy white mycelium against green/black mold, which is the colour contrast you want. Weaknesses: bags are not top-down beds, and the labels are per image, so grid-cell ground truth needs your own labelling. Single-infected merges green and black. Resize to 640x480 and check the framing and background (plastic bag glare) yourself.

### 2. MyceliumSeg: Mycelium Dataset with Edge-Precise Annotation, Zenodo
- Link: https://zenodo.org/records/15224240
- Licence: CC BY 4.0. Total file size: 56.5 GB (large archives). Image count and resolution: not stated on the page.
- Content: mycelium segmentation masks (labeled and unlabeled archives). The page does not say whether it contains contamination. Archive names like "MYG_PDA_TEMP" suggest lab agar or culture media, not cultivation beds.
- Fit: POOR to PARTIAL. It may help for healthy-mycelium segmentation only. No mold class is confirmed. Do not download the full 56 GB. The labeled zips are small (labeled-GL 1.5 GB, labeled-MYG_PDA_TEMP 108 MB, labeled-GS_PO_TS 127 MB).

### 3. Turkish Agaricus bisporus disease images (Albayrak et al., Mantar Dergisi 2024)
- Paper: https://dergipark.org.tr/en/pub/mantar/issue/84283/1452976 (DOI 10.30708/mantar.1452976)
- About 7,250 diseased and about 1,800 healthy images, three lighting setups, four disease classes (not named on the page; whether cobweb is included is unconfirmed).
- No dataset link, no dataset licence (the CC BY notice covers the article only). Resolution not stated. Subject is mushroom bodies, not bed or substrate surface.
- Fit: POOR as a download, since no public dataset was found. Conceptually the closest to Agaricus disease, so it is worth emailing the authors. Related follow-up: https://mdpi.com/2073-4395/15/1/226 (Agronomy 2025, 3,195 images: 2,464 infected, 731 healthy). I did not verify whether that dataset is public.

### 4. MobileMold (food mold, not mushroom)
- Paper: https://arxiv.org/html/2603.01944v1. Dataset page: https://mobilemold.github.io/dataset/. Search snippets say it is also on Kaggle, which I did not verify.
- 4,941 smartphone-microscope images of 11 foods (1,842 mold, 3,099 no mold). Licence not stated in the paper.
- Fit: POOR for your case (wrong substrate, microscope close-ups). Only useful as generic mold-vs-clean colour data.

## UNVERIFIED Roboflow Universe candidates (403 on fetch; snippet info only)

| Project | Link | Snippet info |
|---|---|---|
| Contamination Detection (workspace "mushroom") | https://universe.roboflow.com/mushroom/contamination-detection | Object detection, ~4,763 images (version 7). Annotation filenames hint at Healthy / Contaminated classes. Licence unknown. Most promising, so check it first. |
| polluted mushroom bag (esdl) | https://universe.roboflow.com/esdl/polluted-mushroom-bag | Single class "pollution", bag contamination. Counts and licence unknown. |
| SUB-MEDS FINAL | https://universe.roboflow.com/ronins-workspace-fdwgn/sub-meds-final | Classes reported as Healthy, Bad, Black Mold (Mucor spp.), Green Mold (Trichoderma spp.). The only snippet naming Trichoderma. Counts and licence unknown. |
| Molds (baibua) / Mold Detect S | https://universe.roboflow.com/baibua/molds-4n7zr , https://universe.roboflow.com/baibua/mold-detect-s-f3os8 | Tiny (about 18 images listed); mentions Trichoderma. Context unknown. |
| chen | https://universe.roboflow.com/junbang/chen-uzqak | API text names Aspergillus flavus and Trichoderma viride; no description. |
| Others to eyeball | https://universe.roboflow.com/boxsize/fungineer , https://universe.roboflow.com/kuwwooo/mycodetect-wrcky , https://universe.roboflow.com/korxien/oyster_mushymush , https://universe.roboflow.com/grex/oyster-mushroom-wjiom , https://universe.roboflow.com/jb-test-p2wvw/defectedmushrooms , https://universe.roboflow.com/ca/mushroom_disease2/dataset/ , https://universe.roboflow.com/combineddataset-kykpc/pathogenic-molds-fit-annotate | Surfaced in searches; content unknown. |
| Generic mold (non-mushroom) | https://universe.roboflow.com/testpublic/mold_detection-f4e2q (Mold / No_Mold, CC BY 4.0 per snippet), https://universe.roboflow.com/aravdash/mold-detection-jykli | Not mushroom. Low relevance. |

Roboflow general note (not verified for each project): browsing is free, but downloading the dataset export normally needs a Roboflow account; images can usually be viewed without login. Roboflow projects also often carry augmented images, which would distort colour statistics.

## Fit verdict for 640x480 top-down RGB grid-cell analysis

1. Best verified: Mendeley jrbx34k77g v2. Use it as an off-the-shelf healthy-vs-green/black-mold colour sample set, and label grid cells yourself.
2. Next, once checked in a browser: Roboflow contamination-detection and SUB-MEDS FINAL. If they have bounding boxes, they could give cell-level labels.
3. Nothing found for cobweb mold (Cladobotryum) imagery or for top-down bed/casing views. Expect to photograph your own bed, or contact the Turkish group for their data.

## Not found / gaps
- No Kaggle mushroom-contamination, Trichoderma or cobweb dataset.
- No Figshare or Open Images-style hit.
- Search tool is US-only and snippet-based, so recall is limited.
