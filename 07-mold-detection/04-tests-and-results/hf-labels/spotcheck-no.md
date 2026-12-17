# Spot-check of `label=no` rows (independent visual review)

Source: `spotcheck-sample.csv`, the 20 rows with `label=no`. Each image was viewed directly with no access to `labels-merged.csv` or `labels-*.csv`. Ambiguous areas were looked at again in full-resolution crops.

| # | file | original label | my verdict | colour seen | rough area | confusers | agree? |
|---|------|---------------|-----------|-------------|-----------|-----------|--------|
| 1 | IMG20230519141352.jpg | no | no | white mycelium, beige straw | - | oyster fruit bodies, primordia knot, glare | yes |
| 2 | IMG20230519142557.jpg | no | no | white/beige | - | ink marks, plastic glare | yes |
| 3 | IMG20230519172257.jpg | no | unsure | dark brown/black wet patches, no green | ~30% of frame | heavy condensation, wet rot/bacterial blotch-like browning | unsure |
| 4 | IMG20230519172653.jpg | no | no | yellow-brown substrate | - | aged/yellowed substrate, brown streaks, blue strings | yes |
| 5 | IMG20230519141356.jpg | no | no | white/beige | - | fruit bodies, primordia, shadows | yes |
| 6 | IMG20230519142609.jpg | no | no | grey-brown (shadow) | - | deep shadow on lower bag (zoom: no colonies) | yes |
| 7 | IMG20230519142727.jpg | no | no | white/beige | - | fruit body, pink ink | yes |
| 8 | IMG20230519142527.jpg | no | no | white plus yellow droplets | - | yellow metabolite droplets on mushroom and bags | yes |
| 9 | IMG20230519141620.jpg | no | no | dense white mycelium, orange straw | - | white primordia, hand | yes |
| 10 | IMG20230519172353.jpg | no | no | yellow-brown | - | yellowed substrate, blue string | yes |
| 11 | IMG20230519142838.jpg | no | no | white/beige | - | fruit bodies, wet floor | yes |
| 12 | IMG20230519142501.jpg | no | no | white/beige | - | yellowish background bags, pink ink | yes |
| 13 | IMG20230519141151.jpg | no | no | white/beige | - | fruit cluster, low light | yes |
| 14 | IMG20230519142700.jpg | no | no | white plus yellow/orange | - | yellow exudate, straw, ink | yes |
| 15 | IMG20230519143019.jpg | no | unsure | one small dark-green spot on a grain | <1% | sprouted grain/grass shoots (green), dark voids | unsure |
| 16 | IMG20230519142506_01.jpg | no | no | white/beige | - | fruit bodies, ink | yes |
| 17 | IMG20230519172701.jpg | no | no | yellow-brown | - | yellowed substrate, brown streaks | yes |
| 18 | IMG20230519140627_01.jpg | no | no | white/yellow | - | yellowed bag sections, fruit cluster | yes |
| 19 | IMG20230519141202.jpg | no | **yes** | **pale grey-teal / blue-green, powdery** | **~50-60% of bag surface** | condensation, orange droplets | **NO (missed mold)** |
| 20 | IMG20230519142614.jpg | no | no | white/beige | - | fruit bodies, ink, blur | yes |

## Agreement

- Clear agreement: **17/20 (85%)**
- Clear disagreement: **1/20 (5%)**. IMG20230519141202.jpg is a heavily infected bag with pale grey-teal Trichoderma-type sporulation, labelled `no`.
- Unsure: **2/20 (10%)**. 172257 shows wet dark-brown rot but no green mold. 143019 has a tiny green spot that could be an early colony or a sprouted grain.
- Agreement excluding unsure: **17/18 (94%)**

## Judgement

The `no` labels are mostly reliable. 17 of 20 are clean bags, and the things that could be mistaken for mold (yellow exudate, yellowed substrate, shadows, ink, condensation) were handled correctly.
The one miss is serious and matches the suspected failure mode: an obvious, widespread pale grey-teal infection was labelled `no`. This suggests the labeller under-detects desaturated grey-teal mold, even when it is large.
Treat `no` labels as about 90-95% trustworthy. Before training, re-screen every `no` with a grey-teal/blue-green colour filter or a second pass, and route `unsure` cases (wet rot, tiny green specks) to a human.
