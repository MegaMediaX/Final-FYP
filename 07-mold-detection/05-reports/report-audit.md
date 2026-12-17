# Audit of mold-detection-report.md (Opus, 2026-12-17)

Verdict: safe to hand to Marven after the fixes below, with the open items flagged. No overclaims needing change were found. Ameer items are recommendations only; nothing says anything was sent or applied to his files.

## Errors found and fixed in the chapter (8)
1. Cobweb per-speed rows came from a table mixing sharp and soft runs (5/8, 6/7, 8/8, 6/6 = 25/29) under a 22/25 header. Replaced with the soft-only table in synthetic-v3-tables.md section 5: 4/6 [0.22,0.96], 6/7 [0.42,1.00], 6/6 [0.54,1.00], 6/6 [0.54,1.00]; median delays 10/10/4/2 h. Note added explaining the two tables.
2. "Only one of 32 settings" for s_min was wrong: four settings tie (s08, s08g200, s08g300, s08A300); the pick was arbitrary (tuning-log.md L58-60). Reworded. The settings count is itself contested (31 table rows vs 32 in synthetic-v2-evaluation.md), so neither is quoted.
3. Wrong citation "v2.2 eval sections 3 and 8": that file has sections 1-4 only; section 8 is in v2-bugs-v3.md. Fixed.
4. DEGRADED 6.3% to 0.1% is in v2.2 eval section 1 (C2), not section 2. Fixed.
5. 6,432 v2b frames is the total over both cameras (3,216 each, v2-bugs.md item 3). Clarified.
6. Integration run example pointed inside 03-code; changed to ../06-integration/photos and ../06-integration/mold_out.
7. Only v1 molddet.run was shown. Added a molddet2.run line (verified exit 0, status.json written). Notes added: both process only CAM1 unless the config lists more cameras; molddet2 without --config uses global card mode, which raises WATCH only.
8. evaluate2 lines ended in "..." and could not run. Replaced with the full flags from tuning/final_runs.sh and synthetic-v3-run_all.sh, the frozen SHA bd4647bb...2a0d, and the no-casing flags (flags exist in evaluate2.py L903-923).

## Commands checked
`--help` for molddet2.run, synth.generate_v2b, synth.generate_v3, evaluate2.py; fake_stream, frame_reader (8 saved, 0 rejected), molddet.run, molddet2.run, status_export: all exit 0, outputs in a scratch folder. pytest suites not re-run by the auditor; the lead ran the full suite separately (304 passed).

## Open items (not changed)
1. Design review L6 says the green rule needs no growth; chapter section 2.2 implies growth drives detection (requirement 1.5).
2. "28 distinct scenes" is an upper bound: same-minute linking may chain bags together.
3. Section 4.2 should also cite code-review-v2-fixes.md and say M1, M4, M6, M10 were left as they were.
4. v3 frame count is "about 24,000" in the README vs 25,000 in the evaluation; the chapter notes both.
5. Sweep size 31 vs 32 settings: the fix avoids quoting either.
6. Top-level INDEX.md and 07 INDEX.md said the HF no-mold set fired 13/16; current figure is 9/16 (07 INDEX fixed by the lead after this audit).
