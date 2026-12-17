# Spot-check of 'unsure' labels (independent re-view)

Source: `spotcheck-sample.csv`, rows with `label=unsure` (20 of 60). Images viewed one by one,
from downscaled copies (about 900 px). I did not open `labels-merged.csv` or any `labels-*.csv` file.
"Mold" here means visible contaminant mold growth such as Trichoderma (green or blue-green
powdery spores) or dark sporulating patches. It does not mean the white oyster-mushroom mycelium.

| # | File | Batch | Original label | My verdict | Colour | Rough area | Confusers / notes |
|---|------|-------|----------------|------------|--------|------------|-------------------|
| 1 | IMG20230519172350.jpg | 08 | unsure | **no** | white, some yellow-orange substrate | 0% | oyster fruiting body cluster; healthy white mycelium; yellowish straw |
| 2 | IMG20230519140710_01.jpg | 01 | unsure | **yes** | grey to dark green patches inside white fluff | ~10-15% | fingertip, straw glare; dark-green flecks at right edge |
| 3 | IMG20230519172859.jpg | 10 | unsure | unsure | black / dark brown blotch | ~20% | heavy condensation; could be black mold or wet anaerobic rot; near-duplicate of #12, #14, #16 |
| 4 | IMG20230519172248.jpg | 08 | unsure | unsure | black patch | ~15% | white mushroom primordia, condensation droplets, plastic glare |
| 5 | IMG20230519172102.jpg | 08 | unsure | **no** (low conf.) | black, shiny, cap-shaped lumps | n/a | look like dead or dried mushroom pins, not a mold colony; grass blade in front; near-duplicate of #20 |
| 6 | IMG20230519172234.jpg | 08 | unsure | unsure | dark grey / black smudges | ~15% | condensation, wet brown straw, plastic folds |
| 7 | IMG20230519141822.jpg | 04 | unsure | **yes** | blue-green, powdery | ~15% | the plainest Trichoderma in the set; yellow binding strips |
| 8 | IMG20230519143140_01.jpg | 07 | unsure | **yes** | dark green / black spot clusters | ~3% | marker writing on bag, hand, yellow strip |
| 9 | IMG20230519143147_01.jpg | 08 | unsure | **yes** | dark grey-green spots | ~3% | same bag as #8; marker writing |
| 10 | IMG20230519143152_01.jpg | 08 | unsure | **yes** (low conf.) | dark grey-green spots | ~3% | same bag as #8; motion blur; marker writing |
| 11 | IMG20230519172928.jpg | 10 | unsure | unsure | black, smooth patches | ~25% | could be black contamination or water-soaked rotting substrate; grass blade |
| 12 | IMG20230519172852.jpg | 10 | unsure | unsure | black / dark brown blotch | ~20% | near-duplicate of #3; condensation |
| 13 | IMG20230519141835.jpg | 04 | unsure | **yes** | green, granular spots in a band | ~5% | white mycelium all around; straw |
| 14 | IMG20230519172853.jpg | 10 | unsure | unsure | black / dark brown blotch | ~20% | near-duplicate of #3 |
| 15 | IMG20230519172107.jpg | 08 | unsure | unsure | dark brown / black water-soaked area | ~15% | small black dead pins; loose straw in front |
| 16 | IMG20230519172900.jpg | 10 | unsure | unsure | black / dark brown blotch | ~20% | near-duplicate of #3 |
| 17 | IMG20230519141626.jpg | 04 | unsure | **no** | white mycelium, orange straw | 0% | orange-brown straw seen through plastic; glare |
| 18 | IMG20230519172726.jpg | 10 | unsure | unsure | dark brown / black over much of bag | ~30% | spent or rotting bag; condensation; white primordia at bottom left |
| 19 | IMG20230519143032.jpg | 07 | unsure | **yes** (low conf.) | small dark-green cluster, dark brown zone at left | ~1-2% | yellow sulphur-like substrate, primordia, marker writing |
| 20 | IMG20230519172103.jpg | 08 | unsure | **no** (low conf.) | black, cap-shaped lumps | n/a | near-duplicate of #5 |

## Counts

- Resolved: **11 / 20**. Of these, 7 are yes (#2, 7, 8, 9, 10, 13, 19) and 4 are no (#1, 5, 17, 20). Four of the 11 are low-confidence calls (#5, 10, 19, 20).
- Still unsure: **9 / 20** (#3, 4, 6, 11, 12, 14, 15, 16, 18). All 9 come from the 17:2x shots in batches 08 and 10. Each shows black or dark-brown blotches under heavy condensation, so from RGB alone I cannot tell black mold from wet rot or dead primordia.
- Near-duplicates: #3, 12, 14 and 16 show the same scene, and so do #5 and 20. That leaves about 15 distinct scenes, not 20.
- Agreement with the original label: 9/20 (the ones I also left unsure).

## Judgement

1. Do not drop the whole unsure class: 11 of the 20 resolve on a closer look, 7 of them to clear green mold, so excluding the class would throw away real positives such as #7 and #13.
2. Re-label the 11 resolved images, and exclude from scoring only the 9 "black blotch under condensation" images (better still, give them their own `dark_unknown` tag). They are ambiguous even to a careful human, and the near-duplicates would count the same scene several times.
3. Report results with and without the black-blotch set, and dedupe the near-identical frames before any train/test split, so the same scene does not land on both sides.
