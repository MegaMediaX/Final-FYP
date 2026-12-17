# Independent spot-check of 'yes' labels (hf-trichoderma)

Source: the 20 rows with label=yes in `spotcheck-sample.csv`. I looked at each image myself with Read and did not open labels-merged.csv or labels-*.csv.
Area is a rough share of the visible bag surface. Every image has a "siva" watermark in the bottom-left corner, so it is not repeated per row.

| File | Original label | My verdict | Colour | Rough area | Confusers | Agree? |
|---|---|---|---|---|---|---|
| IMG20230519142047.jpg | yes | yes | grey-green speckled patches | ~10-15% | palm-leaf tie, straw, yellow pinhead primordia, condensation | yes |
| IMG20230519142112.jpg | yes | yes (weak) | faint blue-green specks | ~3-5% | tie, condensation, bag glare, primordia | yes |
| IMG20230519141117.jpg | yes | yes | blue-green powdery patches | ~8% | dark wet straw, hand at edge | yes |
| IMG20230519141720.jpg | yes | yes | dark green / black-green band | ~20% | marker writing on bag, glare, tie | yes |
| IMG20230519172531_01.jpg | yes | yes | black / dark brown (not green) | ~30% | dark shadow between bags, wet glare; colour not typical Trichoderma green | yes |
| IMG20230519142348.jpg | yes | yes | blue-green powdery | ~25% | large marker numbers, tie, condensation | yes |
| IMG20230519142104.jpg | yes | unsure | possible faint green flecks | ~0-5% | motion blur, straw, tie, bag glare | partial |
| IMG20230519141812.jpg | yes | yes | blue-green patch | ~5% | hand, glare, tie | yes |
| IMG20230519142336.jpg | yes | unsure | at most a small dull grey-green smudge near the right edge | ~0-2% | mostly white mycelium and primordia; straw, glare, tie | partial |
| IMG20230519141910.jpg | yes | yes | blue-green patches | ~8% | ties, background bags, glare | yes |
| IMG20230519141524.jpg | yes | yes | grey-green widespread | ~30% | blur, ties, dark background | yes |
| IMG20230519172526.jpg | yes | yes | black / dark brown | ~30% | shadow, glare, divider pole; black rather than green | yes |
| IMG20230519141252.jpg | yes | yes | blue-green, dense | ~40% | purple marker strokes, glare | yes |
| IMG20230519141752.jpg | yes | yes | green patch | ~5-8% | glare, dark straw | yes |
| IMG20230519141234.jpg | yes | yes | blue-green bands | ~25% | purple marker, tie, primordia | yes |
| IMG20230519141713.jpg | yes | yes | dark green-black | ~20% | blur, glare, tie edge | yes |
| IMG20230519172540.jpg | yes | yes | black / dark brown | ~30% | shadow, divider pole; black rather than green | yes |
| IMG20230519141255.jpg | yes | yes | blue-green, dense | ~35% | purple marker, tie, primordia | yes |
| IMG20230519141824.jpg | yes | yes | blue-green patches | ~10-15% | two ties, glare, dark straw | yes |
| IMG20230519141236_01.jpg | yes | yes | blue-green bands | ~35-40% | primordia, glare, tie | yes |

## Agreement

- Clear agreement (I also say yes): 18/20 = **90%**
- Unsure: 2/20 (IMG20230519142104, IMG20230519142336)
- Clear disagreement (I say no): 0/20

## Judgement

1. The 'yes' labels look trustworthy. About 90% are plainly correct, and none was a clear false positive.
2. The weak cases are blurry photos or ones with tiny or faint green (142104, 142336, and to a lesser extent 142112). These need human review or a "low-confidence" flag.
3. Three batch-09 images (172526, 172531_01, 172540) show black or dark-brown mold, not green Trichoderma. A "yes" fits "mold visible", but these should not be counted as Trichoderma-green examples when training a colour-based detector.
