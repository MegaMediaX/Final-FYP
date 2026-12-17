# Dataset shortlist (consolidated from the 3 search reports; nothing downloaded yet)
Details and sources: search-kaggle-roboflow.md, search-github-huggingface.md, search-papers.md.

| # | Dataset | Licence | Images | Labels | Fit for grid-cell RGB | Verified |
|---|---|---|---|---|---|---|
| 1 | Mendeley "Mushroom Disease Dataset" jrbx34k77g v2, https://data.mendeley.com/datasets/jrbx34k77g/2 | CC BY 4.0 | 761 bag photos (299 healthy, 147 single-infected, 315 mixed green/black mold) | image-level | Partial: bags not top-down, one time point, but real green mold on healthy background | Yes |
| 2 | Hugging Face sangeetha-s-ads/Trcihoderma-Disease-Oyster-Mushroom-Dataset | Apache-2.0 | 291 JPG, 1-4k px phone photos | none, Trichoderma only, no healthy class | Partial: green-mold colour sampling only | Page opened, images not viewed |
| 3 | Roboflow "mushroom/contamination-detection" (~4,763 img), "SUB-MEDS FINAL" (Trichoderma class) | unknown | ~4,763 | unknown | Unknown | NO (403, snippets only) |
Rejected: GitHub lonlonago (paid $89, unlicensed, unknown origin); Zenodo MyceliumSeg (56 GB, mold unconfirmed); Kaggle (nothing relevant); MobileMold (food, not mushrooms).
Gaps: no cobweb/Cladobotryum images, no bed/compost photos, no top-down 640x480, no time series anywhere.
Literature gap: no paper publishes colour thresholds for green mold on compost or cobweb on mycelium. AHDB: Trichoderma shows as white mycelium first, green 3-5 days later, so a green-pixel rule detects late.
