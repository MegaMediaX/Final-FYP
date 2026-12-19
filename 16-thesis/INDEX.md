# 16-thesis: final thesis (19 Dec 2026)

Written by AI agents from the project files. Nothing was committed, pushed or sent. No board was touched. No received code was run, and no TEST image was opened.

| File | What it is |
|---|---|
| **`THESIS-FINAL.pdf` / `THESIS-FINAL.docx`** | **The version to submit** (after the TO FILLs). 74 pages: front matter, 11 chapters, references [1]–[41], Appendices A–F; 18 figures, 28 tables, all numbered in order of appearance. |
| `THESIS-v3.md` | Source of THESIS-FINAL. Body (Ch 1–11) about 11,100 words of prose plus about 4,600 words in tables. 19 `[TO FILL]` markers. Rebuild with `../15-mold-v3/.venv/bin/python v3-work/build_docx.py THESIS-v3.md THESIS-FINAL.docx --pdf THESIS-FINAL.pdf`. |
| `TODO-MARVEN.md` | Ranked list of what only you (or Ameer) can fill in or confirm. |
| `v3-work/` | Inputs for v3: examiner review, engineering additions (calculations), verified references, new figures (`figures/`, `CAPTIONS.md`), and the builder `build_docx.py`. |
| `figures/` | Older figures; those still used are the partner's schematic and test graphs (Figs 2, 3, 17, 18 — consent pending), the HF overlay (Fig 7), the data-log demo (Fig 15) and the viewer screenshot (Fig 16). |
| `THESIS.md`, `THESIS.docx`, `THESIS-v2.docx`, `CORRECTIONS.md` | Earlier, superseded versions (kept; fact-checked source for v3). |

## What changed in v3

- Restructured per the examiner review: rewritten Abstract, Chapter 1 and Conclusion; new Chapter 5 (verification approach); logging and Wi-Fi merged into Chapter 8; results by requirement (Chapter 9); threats to validity (Section 10.3); R6 revision question (Section 10.2).
- Engineering analysis added (Sections 4.4.1–4.8): thermal equations, warm-up, dew point vs cooler cold side, 39 vs 10 ACH and 75 W vs 46 W conflicts, timing, control-law tables, FMEA, power and battery, cost. Each value labelled measured, stated or calculated; all arithmetic re-checked.
- References fixed and extended ([36]–[41]: Zenodo dataset, PatchCore, EfficientNet, ResNet, timm).
- Process clutter removed (file names, review IDs, model names, agent budgets); the AI-use statement, every negative result and every caveat are kept.
