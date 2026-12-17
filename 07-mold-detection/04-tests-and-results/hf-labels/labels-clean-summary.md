# hf-trichoderma cleaned labels

Built from labels-merged.csv (291 rows), recheck-1..5 (148 rows), and the three spot-check notes (60 images). Script ran with python -I; no images or source CSVs modified.

## Counts

- final_label: mold 160, no_mold 80, excluded 51
- colour_class among mold: black 3, dark_ambiguous 14, green 143
- dup groups: 28 (group sizes: 2x4, 4x2, 5x3, 6x2, 7x4, 8x2, 9x1, 10x1, 11x2, 14x1, 15x1, 16x1, 20x1, 27x2, 44x1)
- keep=True (one per group): 28 -> mold 12, no_mold 16, excluded 0

## Change from original AI labels

| original -> final | n |
|---|---|
| no -> excluded | 6 |
| no -> mold | 3 |
| no -> no_mold | 66 |
| unsure -> excluded | 43 |
| unsure -> mold | 16 |
| unsure -> no_mold | 14 |
| yes -> excluded | 2 |
| yes -> mold | 141 |

- Flipped away from a definite original label (yes->not mold, no->not no_mold): 11
- Original unsure resolved to a definite label: 30 (rest of unsure stay excluded)
- Total rows whose label differs from the original in any way (yes->mold and no->no_mold counted as same): 84

## Conflicts (7; final_label=excluded, keep out of scoring)

| file | original | recheck | spot-check | reason |
|---|---|---|---|---|
| IMG20230519142104.jpg | yes | - | unsure | yes spot-check says unsure |
| IMG20230519142336.jpg | yes | - | unsure | yes spot-check says unsure |
| IMG20230519143032.jpg | unsure | unclear | yes | recheck and spot-check disagree |
| IMG20230519143152_01.jpg | unsure | unclear | yes | recheck and spot-check disagree |
| IMG20230519172102.jpg | unsure | unclear | no | recheck and spot-check disagree |
| IMG20230519172103.jpg | unsure | unclear | no | recheck and spot-check disagree |
| IMG20230519172928.jpg | unsure | no_mold | unsure | recheck and spot-check disagree |

## Rules as applied
- no/unsure originals: recheck verdict primary (mold/no_mold; unclear -> excluded). Spot-check compared by strict mapping yes=mold, no=no_mold, unsure=unclear; any mismatch -> conflict.
- yes originals stay mold unless yes spot-check says unsure/no.
- colour_class=black: IMG20230519172526, 172531_01, 172540 (spot-check notes) plus any mold row whose colour is black/dark brown. Other batch-09 rows labelled "dark black-green" by the AI are tagged dark_ambiguous (not confirmed black or green; decide before green-rule scoring).
- dup_group: union-find over 8x8 average-hash Hamming <= 6 OR same filename minute (YYYYMMDDHHMM); hash links only count when frames are within 3 minutes (unrestricted hash links chained 142 of 291 images into one group). Same-minute linking is aggressive and can chain different bags; groups are therefore conservative for group-wise splits. keep = highest confidence, non-excluded, then filename order.
- Groups with differing definite labels (mold vs no_mold) inside one group: 5
  - G005: IMG20230519141113.jpg:mold, IMG20230519141117.jpg:mold, IMG20230519141118.jpg:mold, IMG20230519141119.jpg:mold, IMG20230519141144.jpg:mold, IMG20230519141147.jpg:no_mold, IMG20230519141151.jpg:no_mold, IMG20230519141152.jpg:no_mold, IMG20230519141202.jpg:mold, IMG20230519141210.jpg:mold, IMG20230519141221.jpg:mold, IMG20230519141222.jpg:mold, IMG20230519141223.jpg:mold, IMG20230519141224.jpg:mold, IMG20230519141225.jpg:mold, IMG20230519141228.jpg:mold, IMG20230519141229.jpg:mold, IMG20230519141231.jpg:mold, IMG20230519141234.jpg:mold, IMG20230519141234_01.jpg:mold, IMG20230519141236.jpg:mold, IMG20230519141236_01.jpg:mold, IMG20230519141238.jpg:mold, IMG20230519141239.jpg:mold, IMG20230519141241.jpg:mold, IMG20230519141243.jpg:mold, IMG20230519141245.jpg:mold, IMG20230519141246.jpg:mold, IMG20230519141250.jpg:mold, IMG20230519141250_01.jpg:mold, IMG20230519141252.jpg:mold, IMG20230519141253.jpg:mold, IMG20230519141255.jpg:mold, IMG20230519141257.jpg:mold, IMG20230519141259.jpg:mold, IMG20230519141302.jpg:mold, IMG20230519141303.jpg:mold, IMG20230519141340.jpg:no_mold, IMG20230519141343.jpg:no_mold, IMG20230519141345.jpg:no_mold, IMG20230519141352.jpg:no_mold, IMG20230519141353.jpg:no_mold, IMG20230519141354.jpg:no_mold, IMG20230519141356.jpg:no_mold
  - G007: IMG20230519141501.jpg:no_mold, IMG20230519141502.jpg:no_mold, IMG20230519141504.jpg:no_mold, IMG20230519141508.jpg:mold, IMG20230519141510.jpg:mold, IMG20230519141511.jpg:mold, IMG20230519141512.jpg:mold, IMG20230519141513.jpg:mold, IMG20230519141514.jpg:mold, IMG20230519141515.jpg:mold, IMG20230519141516.jpg:mold, IMG20230519141517.jpg:mold, IMG20230519141519.jpg:mold, IMG20230519141520.jpg:mold, IMG20230519141521.jpg:mold, IMG20230519141523.jpg:mold, IMG20230519141524.jpg:mold, IMG20230519141524_01.jpg:mold, IMG20230519141526.jpg:mold, IMG20230519141526_01.jpg:mold, IMG20230519141529.jpg:mold, IMG20230519141529_01.jpg:mold, IMG20230519141530.jpg:mold, IMG20230519141545.jpg:no_mold, IMG20230519141548.jpg:no_mold, IMG20230519141549.jpg:mold, IMG20230519141550.jpg:mold
  - G011: IMG20230519142045.jpg:mold, IMG20230519142047.jpg:mold, IMG20230519142049.jpg:mold, IMG20230519142053.jpg:mold, IMG20230519142054.jpg:mold, IMG20230519142056.jpg:mold, IMG20230519142103.jpg:mold, IMG20230519142104.jpg:excluded, IMG20230519142106.jpg:mold, IMG20230519142108.jpg:mold, IMG20230519142109.jpg:mold, IMG20230519142111.jpg:mold, IMG20230519142112.jpg:mold, IMG20230519142116.jpg:mold, IMG20230519142118.jpg:mold, IMG20230519142123.jpg:mold, IMG20230519142124.jpg:mold, IMG20230519142130.jpg:mold, IMG20230519142140.jpg:no_mold, IMG20230519142142.jpg:no_mold
  - G014: IMG20230519142437.jpg:mold, IMG20230519142445.jpg:no_mold, IMG20230519142448.jpg:no_mold, IMG20230519142455.jpg:no_mold
  - G024: IMG20230519172400.jpg:no_mold, IMG20230519172403.jpg:no_mold, IMG20230519172434.jpg:no_mold, IMG20230519172437.jpg:no_mold, IMG20230519172442.jpg:no_mold, IMG20230519172451.jpg:excluded, IMG20230519172454.jpg:mold

## Caveat
All labels are AI-made (a first-pass labeller, a second-pass recheck, and Opus spot-checks of only 20 images per class, 60 of 291). No human has reviewed any image. Spot-check agreement was 90% (yes), 85% (no), and 45% (unsure resolved/unsure), so residual error is probably several percent in each class, higher for faint grey-teal mold and for black blotches under condensation. Treat labels-clean.csv as a working set, and have a human verify the test split before reporting accuracy.
