# 16-thesis: complete thesis draft (19 Dec 2026)

Written by an AI agent from the project files. Nothing was committed, pushed or sent. No board was touched. No received code was run.

| File | What it is |
|---|---|
| `THESIS.md` | Source of the thesis (about 16,800 words in total; chapters 1–13 about 11,800). Title page, declaration and AI-use statement, abstract (231 words), contents, lists of figures and tables, chapters 1–13, references [1]–[35], appendices A–G. 45 `[TO FILL: ...]` markers. |
| `THESIS.docx` | Word version made from THESIS.md (Markdown → HTML with markdown-it from `15-mold-v3/.venv`, then LibreOffice `soffice --headless --convert-to docx`). 13 figures embedded, 19 tables, about 66 pages. Apply the department template and update the contents in Word. pandoc and python-docx were not available, and nothing was installed. |
| `TODO-MARVEN.md` | Ranked list of what only a person can fill in or check. |
| `figures/` | 13 PNG figures. `make_figs.py` draws figures 1, 4, 7, 9, 10 and 11 (run with `07-mold-detection/03-code/.venv/bin/python -I figures/make_figs.py /home/marven/Documents/Final-FYP`). The other figures are copies: 2, 3, 5 and 6 come from Ameer's files (consent pending); 8 is `hf-fig5-rule-overlay.png`; 12 is a viewer screenshot from a fake stream; 13 is the synthetic `fyplog` demo plot. |

**Use `THESIS-v2.docx`** (corrected, 67 pages; see CORRECTIONS.md). `THESIS.docx` is the earlier draft.

## Sources used

`06-deliverables/` (skeleton, references, AI-use draft, design decision record); folders `01`–`15`; `12-academic-review/` and `14-review-fixes/` (Appendix B answers each review issue); `15-mold-v3/04-reports/FINAL-REPORT.md` and `POC-REPORT.md`; `15-mold-v3/07-proof-of-concept/locked-run-1/result.json`; `HANDOFF-AMEER.md`; and `00-inbox-raw/extracted/Fyp-balamand/`, which was only read. Appendix A of the thesis maps each claim to its file.

## Honesty rules followed

- No measurement, author, date or result was invented. Anything unknown is marked `[TO FILL]`.
- **Demo:** the real-camera demo on Tue 22 Dec 2026 is described only as planned.
- **Mold detection:**
  - v3 is reported as NOT PASSED.
  - The proof of concept is reported as PASS on Zenodo only and FAIL on Mendeley, with M18K false alarms and D-HF inconclusive.
  - It is described as not blind and not validated on any chamber.
  - The departure from the brief's no-CNN rule is declared.
- **Status of each part:** the thesis keeps four kinds apart: built and tested, built and untested, designed only, and run on the laptop only.
