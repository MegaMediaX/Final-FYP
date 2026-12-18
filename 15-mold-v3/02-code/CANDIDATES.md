# v3 candidate configurations (pre-registered 2026-12-18, before any training; max 8)
Input: RGB, resize shorter side 256 then centre crop 224 (eval); train aug = random resized crop (0.6-1.0), horizontal flip, colour jitter (brightness/contrast 0.2, no hue shift beyond 0.03 so mould colour is kept), small rotation. Class-balanced sampling. Seed 20261218. All use cluster-grouped 5-fold CV on TRAIN+VAL (never TEST). Selection rule: highest mean cluster-level T1 AUC, ties to the smaller model.

| # | Backbone (weights source) | Head / training | Weights licence (verify on card) |
|---|---|---|---|
| C1 | DINOv2 ViT-S/14 (HF facebook/dinov2-small), frozen | logistic regression on CLS+mean-patch features | Apache-2.0 |
| C2 | DINOv2 ViT-B/14 (HF facebook/dinov2-base), frozen | logistic regression | Apache-2.0 |
| C3 | ConvNeXt-Tiny (timm convnext_tiny.fb_in22k_ft_in1k), frozen | logistic regression | Apache-2.0 (timm) |
| C4 | ConvNeXt-Tiny, fine-tuned all layers, lr 1e-4 head 1e-3, 15 epochs, AdamW, cosine | softmax over classes | Apache-2.0 |
| C5 | EfficientNet-B0 (timm efficientnet_b0.ra_in1k), fine-tuned, 20 epochs | softmax | Apache-2.0 |
| C6 | ViT-S/16 (timm vit_small_patch16_224.augreg_in21k_ft_in1k), fine-tuned, 15 epochs | softmax | Apache-2.0 |
| C7 | DINOv2 ViT-S/14, last 4 blocks fine-tuned, lr 2e-5, 10 epochs | linear head | Apache-2.0 |
| C8 | ResNet-50 (timm resnet50.a1_in1k), fine-tuned, 20 epochs (the baseline used in the published Agaricus papers) | softmax | Apache-2.0 |
Label set per dataset: D-ZEN 5 classes; D-HF/D-MEND mold classes map to class "mold" (T2 names green/black mold only where a dataset provides them: none do per-class except by folder name single/mixed-infected). Training head = 6 classes: healthy, bb, cw, db, wb, mold(green/black/unspecified). T1 score s = 1 - P(healthy).
