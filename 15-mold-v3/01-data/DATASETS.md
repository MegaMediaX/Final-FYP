# Datasets used by v3 (licences recorded 2026-12-18; sources from search-reports/)
| Id | Source | Licence (as stated) | Size | Labels | Use |
|---|---|---|---|---|---|
| D-ZEN | Zenodo 20260929, Albayrak, Golcuk, Aktas, "Comprehensive Image Dataset of Agaricus bisporus Diseases Under Controlled Illumination Conditions" (2026-05-17). Cite the accompanying article (Scientific Reports, under review, 2026). Specimen groups, code: Zenodo 24556947 (MIT). | CC BY 4.0 (Zenodo record field `license: cc-by-4.0`) | 9,403 JPG 912x912 (rar 124 MB); only white-light domain ab009 (3,195) used | healthy, bacterial blotch, cobweb, dry bubble, wet bubble (folder names) | train/val/primary locked test |
| D-MEND | Mendeley Data jrbx34k77g v2 (Mazumdar, Shawon, Debnath, Abdullah; Mushroom Development Institute, Savar) | CC BY 4.0 as recorded earlier; Mendeley API gave 502 when re-checked today, re-verify in a browser | 761 JPG | healthy 299, single-infected 147, mixed-infected 315 | cross-domain test + Variant B training |
| D-HF | HF sangeetha-s-ads/Trcihoderma-Disease-Oyster-Mushroom-Dataset | Apache-2.0 (card) | 291 JPG | AI labels only | green-mold training, secondary test |
| D-M18K | M18K growth sample (Zakeri et al., Computers 14(5):199, 2025) | repo code Apache-2.0; IMAGE licence NOT confirmed: local research use only, never redistributed | 150 JPG | assumed healthy | healthy negatives, false-alarm check |
Pretrained weights: recorded per model in `../02-code/CANDIDATES.md` (licence column).
Not used / not obtainable: Albayrak 2025 (Agronomy 15:226) private data; Kaggle sets (need account, licence unknown); Roboflow (blocked, licence unknown); lonlonago (paid); HF oyster maturity set (healthy only, no disease).
Raw data lives in `01-data/raw/` (git-ignored, read-only data, never executed).
