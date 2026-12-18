# Hugging Face search: cultivated mushroom disease / contamination / healthy datasets

Method: HF dataset search API (`/api/datasets?search=`, limit 50-100) over about 40 terms, plus `/api/models?search=` to find model cards that cite datasets. Metadata via `/api/datasets/<id>` and card text via `raw/main/README.md`. Nothing was downloaded.

Search caveat: the HF search matches dataset names and ids, not card text. Terms such as Trichoderma, cobweb, Hypomyces, Lecanicillium, Verticillium, Cladobotryum, Pseudomonas, bacterial blotch, dry bubble, wet bubble, green mold, mushroom cultivation, mushroom contamination, mushroom quality and mushroom defect returned zero datasets. This does not prove that nothing exists on HF.

## Main table

| dataset id | URL | licence | classes | image count | cultivated-mushroom disease relevance | size | direct download method | notes |
|---|---|---|---|---|---|---|---|---|
| sangeetha-s-ads/Trcihoderma-Disease-Oyster-Mushroom-Dataset | https://huggingface.co/datasets/sangeetha-s-ads/Trcihoderma-Disease-Oyster-Mushroom-Dataset | YAML: `license: apache-2.0`. Body: "License: Apache license 2.0" | Card describes Trichoderma disease in oyster mushroom cultivation. Only the disease is named; no healthy class is stated. Files are flat, so no per-class folders | 291 .jpg (293 repo files incl. README and .gitattributes) | yes | 740.8 MB (sum of blob sizes) | `datasets.load_dataset("sangeetha-s-ads/Trcihoderma-Disease-Oyster-Mushroom-Dataset")` (format: imagefolder) or `huggingface-cli download <id> --repo-type dataset`. Public, no login | Already held by the user, so listed for completeness only. Card says images were collected from farms around Coimbatore. Paper: doi 10.1109/IConSCEPT61884.2024.10627894. A second copy exists (see rejected). |
| Project-AgML/oyster_mushroom_maturity_detection | https://huggingface.co/datasets/Project-AgML/oyster_mushroom_maturity_detection | YAML: `license: cc-by-4.0` | Immature, Mature (maturity, not health) | 555 (8,282 bounding boxes) | maybe. Useful only as a source of healthy cultivated oyster mushrooms. No disease labels | ~282 MB (parquet, num_bytes 281,748,197) | `load_dataset("Project-AgML/oyster_mushroom_maturity_detection")`. Public | Card cites Duman et al. 2024, Data in Brief 57:111074, and Mendeley Data doi 10.17632/hf55tkx489.1. The upstream Mendeley set (environmental context) may contain disease or health labels. That is a lead for another lane and was not checked. |
| ybli/yolo-edible-fungi-disease-recognition-instance-segmentation | https://huggingface.co/datasets/ybli/yolo-edible-fungi-disease-recognition-instance-segmentation | none stated | Card (Chinese) says it covers edible-fungi disease recognition for instance segmentation. Class list not given | Unknown. Repo holds only README.md and .gitattributes | maybe. Title says edible-fungi disease, which fits cultivated mushrooms if the species matches | Unknown | Not from HF. The card points to an external netdisk, https://www.data2.cn, which I did not visit. Not directly downloadable from HF | Rejected for download on HF. Worth a manual check of the external link under the data-licence rules. Licence unknown. |

## Leads (models that reference mushroom data, not datasets)

- rahulbarman/oyster-mushroom-disease-classifier (MIT, YOLOv8s-cls oyster disease weights). The card names no dataset.
- MrOrdo/Mushroom.detector cites a Roboflow Universe dataset, mushroom-identifier-lyqa4, under CC BY 4.0. It is a Roboflow link, not HF, and the cited set is likely species detection, not disease. Not checked.
- SorinYang/Mushroom-Safety-Ensemble refers to a 35-species "agricultural" mushroom set in the same HF collection. The set is probably wild or species-ID data. Not checked.

## Rejected (one line each)

- shivamchoughule1/Trcihoderma-Disease-Oyster-Mushroom-Dataset: duplicate of the sangeetha-s-ads set (same 291 file names, Apache-2.0, 21 downloads).
- zkdeng/mushroom_50 and zkdeng/edible_mushroom_50: wild species ID (Agaricus, Amanita, etc.), no disease or cultivation labels, no licence stated.
- Racso777/Mushroom_Dataset: 1,054 wild species images, no card, no licence stated.
- meed2000/fungi-id: one reference image per species (FungiTastic), explicitly not for training, CC BY-NC 4.0.
- bramtoula/fungi_* (5 to 1000 classes): wild fungi (FungiTastic-derived), no disease labels.
- longqt321/fungitastic-mini-300p: wild fungi tar.zst, no card, no disease labels.
- mlnomad/imnet1k_mushroom: ImageNet-derived mushroom subset, no disease labels, no licence stated.
- jlh/uci-mushrooms, mstz/mushroom, moviebrain01/mushroom-classification-clean, sayanroy058, daphneyyy, AnnantJain, yleo/mushroom_test*: tabular edibility data (UCI-style), not images.
- danganhdat/mushroom, satyam-03/mushroom, AhmadAbbass/mushrooms, Helsinki-NLP/mu-shroom, ajChakrarborty/MuShroom-*: text data, not images.
- ClarusC64/*, Project-AgML plant-disease sets (tomato, mango, wheat, etc.): plants, not mushrooms.
- Mushroom-classifier models (dima806, NonoBru, stoerpas, maslesa, etc.): trained models, no dataset of their own.
