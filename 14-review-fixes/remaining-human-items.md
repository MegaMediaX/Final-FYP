# Remaining items that software and documents cannot fix (nothing here is faked)

Each item names who must act. Tick when done; none has been done by the helpers.

## Needs Marven / the team (statements, scope)
- [ ] C1 AI-use and personal-contribution statement: what Marven designed, decided, checked, rejected; which tools; confirm the Balamand AI policy with the supervisor. (Draft skeleton is by the 06-deliverables helper; the personal facts must come from Marven.)
- [ ] C4 write the actual report and read the literature (skeleton and references are in 06-deliverables, not here). Marven must read and understand every cited source.
- [ ] H6 design decision record (which design: 1 ESP32 + PTC heater, or 2 boards + Peltier), role table, one camera protocol, supervisor named; signed off by the team and Ameer.
- [ ] Written consent from teammates (Ameer) for any of their files or photos used in the report (M8).
- [ ] Provide a COMPLETE Mendeley zip (`unzip -t` passes): needed for untouched test U1 (H1, H2).
- [ ] Re-verify the Mendeley licence on the dataset page once downloaded; ask the M18K authors in writing for the licence of the image data (licences.md).

## Needs the board / Ameer (C2, M6, M7, M9, M10)
- [ ] Bench logs for plan steps 2-6 and 8; run them through `10-data-logging`; one multi-hour AUTO run (T/RH/CO2 in-band fractions), one pull-down curve.
- [ ] Real ESP32-CAM photos with and without mold, with the reference card (untouched set U2, M6); one real CAM1 JPEG (read quantisation tables), one calibration grid photo, one static-scene noise capture.
- [ ] Compile-only check of the 13 diffs, then bench checks listed in each proposal (M7), with Ameer's permission.
- [ ] Real capture to validate the 21 data-logging checks; add an R2 fixture that must fail `pump.boot_pulse` (M9).
- [ ] Measure heap/flash after any Wi-Fi implementation (M10).

## Needs human labels (H3)
- [ ] Marven (ideally with a grower or plant pathologist) labels the HF held-out split blind and a sample of M18K; report Cohen's kappa against the AI labels. M18K "healthy" stays an assumption until then.
- [ ] Human labels for U2 before any scoring (untouched-test-protocol.md).

## Needs a git action by the lead
- [ ] Commit `14-review-fixes/untouched-test-protocol.md`, `analysis/untouched_score.py` and the hash table BEFORE any untouched data is scored; record the commit id in the protocol (H2).

## Not done on purpose (would need code changes in frozen or out-of-scope files)
- [ ] M3 aspect-preserving resize in `photocheck.load_photo`; L3 default to all cameras in molddet2; L2 end-to-end test of the CLI tune/score paths; M7/M9 fixtures. Changing the frozen photo check would burn the held-out and untouched sets, so do it only together with a new protocol.
- [ ] H6/M6/M10 beyond documents; L1 academic register and figures (report helper).
