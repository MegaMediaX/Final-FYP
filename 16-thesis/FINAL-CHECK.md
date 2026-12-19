# Final adversarial check of THESIS-v3.md (19 Dec 2026)

Rebuilt `THESIS-FINAL.docx` / `THESIS-FINAL.pdf` (75 pages; 18 figures, 28 tables). Pages checked visually after the rebuild: 2, 15, 36, 60–61. Nothing was committed or sent. No received code was run, no scoring was done and no TEST image was opened.

## What was checked
- **Mold numbers** (Tables 21 and 22, Sections 7.7–7.8, Abstract) checked against `15-mold-v3/03-results/locked-run-1/result.json`, `baseline-v22-run-2/result.json`, `07-proof-of-concept/locked-run-1/result.json` and FINAL-REPORT.md: v3 A/B AUC, recall, FA and their CIs; the 942 D-ZEN CANNOT_JUDGE results; about 89 % flagged on D-MEND; PoC per-seed means for N = 20/50 (D-ZEN 0.996/0.997, D-MEND 0.646/0.713); N = all values; the cross-bank controls; 568.6 s on an RTX 3060; selection AUC 0.9991–0.9999 and B0 with 4.0 M parameters. All match.
- **Engineering arithmetic** (Eqs 4.1–4.10, Tables 4–6, 12–14) recomputed: area 1.457 m², U values, wall gains, ṁc_p 0.268 W/K, 788/39 ACH, τ and 18→25 °C times, the Peltier point (3.90 A, 15.6 A, 63 W, 187 W, COP 0.34), dew points, 3 mm PP 46 W against the brief's 75 W, the 17.0 A / 204 W rail load, the 1.47 and 1.2 margins, battery runtimes, the cost subtotal 146.58–153.59 and the "6–11×" energy ratio. All correct except one label (below).
- **Planned vs built:** the 22 Dec demo is described as planned and not yet done (Section 11.2); calculated, stated and measured values are labelled. Nothing found that says "built" or "measured" for something that was only designed.
- **Caveats in THESIS.md** (not blind, self-asserted timestamps, AI labels, 45 % agreement, M18K licence, synthetic regression check): all kept.

## What I changed in THESIS-v3.md
1. **Table 5 header (Section 4.4.1).** The column was labelled "Initial rise rate", but its values (7.1 / 3.7 / 2.8 °C/h) are Q_gain/C at **25 °C** inside. The rate at 18 °C, which is where an 18→25 °C warm-up starts, would be 10.9 / 5.1 / 3.6. Renamed the column to "Rise rate at 25 °C inside, Q_gain/C (°C/h)".
2. **Table 21, variant B row.** Added the FA interval (0.040–0.169) and the lost caveat from DEVIATIONS item 1: photos of the same bag probably appear in both training and test, so B's figures are likely inflated.
3. **Appendix A rewritten.** It now lists all eight deviations from DEVIATIONS.md in plain words: (1) hash dedup unusable, so embedding leak check, 13/1,302 flagged, likely same-bag leak in B; (2) D-HF clear labels only (160/80, 51 excluded), residual scene leak, test inconclusive; (3) resized whole to 224 × 224, no crop; (4) selection CV on the variant A pool only, tie rule; (5) leak threshold at the 99th percentile; (6) split script given a cls_split column, byte-identical output otherwise; (7) generic weights, hashed before fitting; (8) baseline harness run 1 failed and was rerun, item added after scoring. The old list mixed in two items that are not deviations (2,351/2,729 singleton clusters; macro-F1 not computed). They are kept as "further limitations".
4. **AI-use statement, item 1.** Restored a `[TO FILL]` that THESIS.md had and v3 had dropped: any other AI tool used (chat assistants, translators, grammar checkers, code completion), or a statement that none was used. The rest of the statement is still accurate. It names AI drafting of the report, the engineering calculations and the FMEA, and it says no person labelled any image.
5. The `[TO FILL]` count is now **19** (it was 18). Updated `TODO-MARVEN.md` and `INDEX.md` to match.

## Not changed / for Marven
- References [36]–[41] and the status groups in Appendix F were not re-verified one by one in this pass. The earlier checks are in `v3-work/references-verified.md`.
- The FMEA scores, the student-contribution TO FILLs and Ameer's consent are still open (TODO-MARVEN.md).
