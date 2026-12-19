# Engineering additions for THESIS.md (ready to insert)

Prepared 19 December 2026 for `16-thesis/THESIS.md`. **THESIS.md was not edited.** Each block below is written to drop into the thesis at the section number given. It uses only project files; the source of every number is given beside it.

**Evidence labels used in every table and equation** (keep them when inserting):

| Label | Meaning |
|---|---|
| **[firmware]** | Read from the firmware source text (`09-firmware-review/proposals/automatic_control_code.baseline.ino`, a copy of Ameer's sketch). Shows what the code says, not what the board does. |
| **[brief]** | Stated in the design brief of 4 December 2026 (`00-inbox-raw/extracted/Fyp-balamand/Ameer_Design_Brief_2026-12-04.md`). Mostly the author's estimates or supplier listings. |
| **[study]** | Stated in the calculation-only thermal study of 10 December 2026 (`00-inbox-raw/extracted/Fyp-balamand/thermal_study/cooling system thermal study report.pdf`). |
| **[hw-file]** | Stated in `hardware.md`, `status.md`, `plan.md` or the 4 December design review in `00-inbox-raw`. |
| **[computed]** | Recomputed for this report from the stated inputs (project Python, `15-mold-v3/.venv/bin/python -I`). Arithmetic check, not a measurement. |
| **[measured]** | Measured on hardware by the hardware team (single bench runs, no reference instrument). |
| **[TO FILL]** | Not in any project file. No value has been invented. |

Nothing in this file is a measurement unless labelled [measured]. No section below was tested on the chamber.

Suggested placement summary:

| New section | Inserts after | Fills gap |
|---|---|---|
| 4.4.1 Worked thermal-load analysis | end of 4.4 | Equations behind Table 4, arithmetic check, warm-up time, Peltier model, dew point, energy |
| 4.5.1–4.5.6 Control law | end of 4.5 (after Figure 4) | Formal state, equations, transition tables, sensor selection, timers, stage targets not implemented |
| 4.8.1 Failure-mode and effects analysis | end of 4.8 | FMEA table |
| 4.9 Power budget | new section after 4.8 | Load table, rail currents, battery runtime |
| 4.10 Cost estimate of the 4 December design | new section after 4.9 | Brief's BOM, priced subtotal, gaps |
| 7.8.1 Anomaly-detector method | inside 7.8, after "Idea" paragraph | Equations and pseudo-code of the healthy-only detector |
| 10.5 Definitions of evaluation metrics | new section after 10.4 (or as 10.0) | Formal metric definitions for control and detection |

Table and equation numbers below use a `-A` suffix (e.g. Table 4-A, Eq. 4.1) so they cannot collide with existing numbering; renumber when inserting.

---

## 4.4.1 Worked thermal-load analysis

This section sets out the equations behind Table 4 and checks the arithmetic. Every input comes from the thermal study [study]; every result was recomputed [computed]. **All values are calculated estimates; none has been measured** (no pull-down test or cooler current test exists, Table 12).

**Chamber surface.** Outside dimensions 0.680 × 0.465 × 0.360 m [brief, study]:

> A = 2(0.680·0.465 + 0.680·0.360 + 0.465·0.360) = 2(0.3162 + 0.2448 + 0.1674) = **1.457 m²** [computed; study: 1.457 m²]  (Eq. 4.1)

Using outside dimensions for the wall area slightly overstates the heat-transfer area of a tapered box; the inside dimensions are [TO FILL].

**Overall wall transmittance** (series resistances; film coefficients and conductivities as assumed by the study):

> U = 1 / (1/h_i + t_PP/k_PP + t_XPS/k_XPS + 1/h_o)  (Eq. 4.2)

with h_i = 5 W/m²K, h_o = 10 W/m²K, t_PP = 2 mm, k_PP = 0.22 W/mK, k_XPS = 0.034 W/mK [study, assumptions not measured].

**Table 4-A. Wall transmittance and wall heat gain at 35 °C outside** [computed from study inputs].

| XPS thickness | 1/U (m²K/W) | U (W/m²K) | Q_wall at 25 °C inside, ΔT = 10 K (W) | Q_wall at 18 °C, ΔT = 17 K (W) | Study's value (W) |
|---|---|---|---|---|---|
| 0 | 0.200 + 0.009 + 0 + 0.100 = 0.309 | 3.235 | 47.1 | 80.1 | 47 / 80 |
| 2 cm | 0.309 + 0.588 = 0.897 | 1.114 | 16.2 | 27.6 | 16 / 28 |
| 5 cm | 0.309 + 1.471 = 1.780 | 0.562 | 8.2 | 13.9 | 8 / 14 |

> Q_wall = U · A · (T_out − T_in)  (Eq. 4.3)

**Ventilation (sensible only).** The study assumes n = 10 air changes per hour of V = 0.080 m³, ρ = 1.2 kg/m³, c_p = 1005 J/kgK [study]:

> ṁc_p = ρ · c_p · n·V / 3600 = 1.2 · 1005 · 0.80 / 3600 = **0.268 W/K** [computed; study: 0.268 W/K]  (Eq. 4.4)
>
> Q_vent = ṁc_p · (T_out − T_in) = 2.7 W at 25 °C, 4.6 W at 18 °C [computed]

The 10 ACH figure is an assumption of the study. The firmware does not ventilate on a schedule; it runs the fans on CO2 > 1000 ppm or RH > 95 % (Section 4.5), so the real air-change rate is [TO FILL: from a logged run]. For reference, the 4 December brief gives the 80 mm fan as about 63 m³/h [brief]; one such fan running continuously would give 63/0.080 = **788 ACH** [computed; design review: "about 790"], and 10 ACH corresponds to a fan duty of 0.80/63 = 1.3 %, i.e. about **7.6 s of fan time per 10 min** [computed]. The brief's example duty (30 s every 10 min, 5 %) gives about 3.2 m³/h ≈ **39 ACH** [computed], four times the study's assumption; with 39 ACH the ventilation term at 25 °C rises from 2.7 W to about 10.5 W [computed estimate]. The fan's real delivered flow through the box is [TO FILL].

**Internal gain.** 14 W in total: compost metabolism 5 W (10 kg × 0.5 W/kg, a ×2.7 allowance over a published 0.18 W/kg plant average), CO2 fans 5 W, humidifier 2 W, cold-side fan 2 W [study]. The compost mass of 10 kg is an assumption [TO FILL: actual fill].

**Total gain** (Eq. 4.5): Q_gain = Q_wall + Q_vent + Q_int. Recomputed totals: 64 / 99 W (no insulation, 25 / 18 °C), 33 / 46 W (2 cm), 25 / 32 W (5 cm) [computed; identical to Table 4 after rounding].

**Warm-up when the cooler is off.** First-order lumped model with heat capacity C = 32.5 kJ/K for the loaded chamber (10 kg compost at c ≈ 3000 J/kgK plus air and walls) [study]:

> τ = C / (UA + ṁc_p),  T_∞ = T_out + Q_int / (UA + ṁc_p),  T(t) = T_∞ − (T_∞ − T₀)·e^(−t/τ)  (Eq. 4.6)
>
> t(18 → 25 °C) = τ · ln[(T_∞ − 18)/(T_∞ − 25)]  (Eq. 4.7)

Worked example, no insulation: UA + ṁc_p = 3.235·1.457 + 0.268 = 4.981 W/K; τ = 32 500/4.981 = 6 525 s = **108.7 min**; T_∞ = 35 + 14/4.981 = 37.8 °C; t = 108.7 · ln(19.81/12.81) = **47.4 min** [computed; study: τ 109 min, 47 min].

**Table 4-B. Warm-up figures, loaded chamber, cooler OFF, 35 °C outside** [computed; matches the study to rounding].

| Insulation | Initial rise rate Q_gain/C (°C/h) | τ (min) | 18 → 25 °C (min) |
|---|---|---|---|
| None | 64/32 500 × 3600 = 7.1 | 108.7 | 47.4 |
| 2 cm XPS | 3.7 | 286.4 | 96.8 |
| 5 cm XPS | 2.8 | 498.5 | 133.0 |

These times are long compared with the firmware's 3 min minimum ON/OFF and 1 s decision tick, which supports simple on/off control with a 3 K hysteresis band (24/21 °C). This is an inference from the model, not a measured result.

**Peltier capacity.** The study uses the standard thermoelectric equations per module with module parameters S = 51.3 mV/K, R = 2.38 Ω, K = 0.438 W/K derived from TEC1-12705 ratings, four modules in parallel [study]:

> I = [V − S(T_h − T_c)] / R  (Eq. 4.8)
>
> Q_c = S·I·T_c − ½·I²·R − K·(T_h − T_c)  (per module, T_c in kelvin)  (Eq. 4.9)
>
> COP = Q_c / (V·I)  (Eq. 4.10)

Worked check, configuration B (cold-side fan), 25 °C inside, V = 12 V, T_h = 65 °C, T_c = 12 °C (hot and cold side temperatures from the study's heat-sink model): I = (12 − 0.0513·53)/2.38 = 3.90 A per module → **15.6 A** for four; Q_c = 0.0513·3.90·285.15 − ½·3.90²·2.38 − 0.438·53 = 57.1 − 18.1 − 23.2 = 15.7 W per module → **63 W**; P = 12 × 15.6 = **187 W**; COP = **0.34** [computed; study: 64 W, 187 W, 15.6 A, 0.34]. The other three operating points of Table 4 reproduce to within 1 W (configuration A at 18 °C gives 29 W against the study's 30 W) [computed]. The model's current was compared in the study with one independent teardown test at 14.5 V (4.58 A model against about 4.2 A measured by a third party, about 9 % high) [study]; it has not been checked on the project's kit [TO FILL: measured current at 12 V, plan step 5].

**Balance temperature.** The lowest temperature the cooler can hold is the T_in at which Q_c(T_in) = Q_gain(T_in) (Table 4, last rows) [study]. A capacity-to-gain ratio Q_c/Q_gain at 25 °C below 1 means the cooler cannot hold 25 °C (no insulation, kit A: 36/64 = 0.56) [computed].

**Dew point on the cold side.** Magnus approximation (standard constants a = 17.62, b = 243.12 °C; textbook values, not project data):

> γ = ln(RH) + a·T/(b + T),  T_dew = b·γ/(a − γ)  (Eq. 4.11)

At 22 °C / 90 % RH, T_dew = **20.3 °C** [computed; study: "about 20 °C"]. At 17 °C / 90 % RH, T_dew = **15.3 °C** [computed; brief: 15.3 °C]. The cold fins run at about 12 °C with the fan and about 0 °C without [study, calculated], so both configurations condense water; the latent load is not in the model [study]. The condensate rate is [TO FILL].

**Daily energy of the cooler.** Duty cycle d ≈ Q_gain/Q_c at the operating point, and

> E_day = d · P_in · 24 h  (Eq. 4.12)

At about 22 °C inside the study gives d = 84 % (kit A, 5 cm), 66 % (kit B, 2 cm) and 48 % (kit B, 5 cm), and 3.8, 3.1 and 2.3 kWh/day [study]. Recomputing with the cooler input alone (179 or 187 W) gives 3.6, 3.0 and 2.2 kWh/day [computed]; the study's figures correspond to about 190–200 W, i.e. they appear to include the fans (cooler ≈ 15.5 A plus fans ≈ 1 A at 12 V ≈ 198 W, [study, electrical table]). Both are estimates; the difference is within the model's uncertainty. The cooler alone is therefore expected to use about **6 to 11 times** the daily energy of the ~15 W no-heat load assumed in the 4 December brief (2.2–3.8 kWh/day against 15 W × 24 h = 0.36 kWh/day) [computed].

**Discrepancy with the 4 December brief.** The brief states that "bare 3 mm plastic loses ~75 W at 10 °C delta, 10 mm foam ~22 W (my estimate)" [brief]. With the study's film coefficients (Eq. 4.2), 3 mm PP gives U = 3.19 W/m²K and 46 W at ΔT = 10 K, and 10 mm XPS (k = 0.034) gives 24 W [computed]. The brief's 75 W would need U ≈ 5.1 W/m²K, i.e. higher film coefficients than the study assumes [computed]. The foam figure agrees; the bare-box figure does not. The two documents use different, unstated assumptions; neither has been measured. The study's 0 °C heat-loss figures (94 W bare, 32 W with 2 cm, 16 W with 5 cm at 20 °C inside) [study] reproduce as 94.3, 32.5 and 16.4 W from Eq. 4.3 with ΔT = 20 K and no ventilation or internal term [computed], so they are wall losses only.

**Heating (not in the current design).** For the brief's PTC heater, I = 70 W/12 V = **5.8 A** [computed; brief: 6 A], and with a 22 W loss the heater duty would be 22/70 = **31 %** [computed; brief: "~30 %"]. The current build has no heater, so it cannot hold 18 °C in a room colder than that (Section 4.4).

---

## 4.5.1 Controller structure

The firmware is a single-loop, sampled, on/off (bang-bang) controller with hysteresis and minimum dwell times, one independent rule per actuator [firmware]. Timing:

**Table 4-C. Sampling and decision timing** [firmware].

| Quantity | Symbol | Value | Source line (baseline .ino) |
|---|---|---|---|
| Control decision period | T_ctrl | 1 s | `CONTROL_INTERVAL_MS = 1000` |
| DHT22 read period | T_DHT | 5 s (first read after 2 s) | `DHT_READ_INTERVAL_MS` |
| DS18B20 read period / conversion | T_DS | 5 s / ≥ 800 ms, 12-bit (0.0625 °C) | `DS_READ_INTERVAL_MS`, `DS_CONVERT_TIME_MS` |
| CO2 read period / reply timeout | T_CO2 | 5 s / 200 ms | `CO2_READ_INTERVAL_MS` |
| CO2 warm-up after boot | T_warm | 180 s | `CO2_WARMUP_MS` |
| Soil read period / settle time / samples | T_soil | 60 s / 150 ms / mean of 10 | `soilReadIntervalMs`, `SOIL_SETTLE_MS`, `SOIL_SAMPLES` |
| Status print period | — | 5 s | `SUMMARY_INTERVAL_MS` |

Because the decision runs every 1 s but sensors update every 5 s (60 s for soil), the controller acts on a zero-order-hold of the last valid reading.

## 4.5.2 State and measured variables

Let k index the 1 s decision ticks. The controller's measured inputs are:

- θ_a[k]: air temperature from the DHT22; φ[k]: relative humidity from the DHT22;
- θ_c[k]: mean of the valid DS18B20 probes (container/casing temperature);
- c[k]: CO2 concentration (ppm) from the MH-Z14A over UART;
- m[k]: casing moisture index (%), mean of the valid soil probes.

Validity flags v_DHT, v_DS, v_CO2, v_soil ∈ {0, 1} follow the rules in Table 4-F. The discrete controller state is

> x[k] = (mode, u_fan, u_hum, u_cool, u_pump, t_fan, t_hum, t_cool, t_pump, t_boot)

where mode ∈ {AUTO, MANUAL}, u_* ∈ {0, 1} are the relay commands and t_* are the times of the last switch (or last pump pulse); t_boot is the boot time used for the CO2 warm-up.

**Soil moisture index** (linear two-point calibration per probe p, clipped) [firmware]:

> m_p = clip₀¹⁰⁰( 100 · (r_dry,p − r_p) / (r_dry,p − r_wet,p) ),  m = mean of valid m_p  (Eq. 4.13)

with r_dry = 4095 for both probes and r_wet = 1331 and 1734 ADC counts [firmware; set from the 10 December bench test [measured] in a cup of water, not in casing]. r_p is the mean of 10 readings (12-bit, 11 dB attenuation). The index is a relative calibration in water, **not** volumetric water content; its relation to casing moisture is [TO FILL].

**Control temperature** (sensor selection) [firmware]:

> θ_ctrl = θ_a if v_DHT; else θ_c if v_DS; else undefined (NaN)  (Eq. 4.14)

## 4.5.3 Control law per actuator

All four rules are hysteresis relays. For a measurement y with ON threshold y_on and OFF threshold y_off, the generic "switch on when high" rule is

> u[k] = 1 if u[k−1] = 0 and y[k] > y_on;  u[k] = 0 if u[k−1] = 1 and y[k] ≤ y_off (or < y_off, see Table 4-D);  otherwise u[k] = u[k−1]  (Eq. 4.15)

subject to a minimum dwell time: a requested change is applied only if k − t_last ≥ T_min (unless forced by a sensor fault or a manual command).

**Table 4-D. Transition table of the AUTO-mode control law** [firmware, lines 341–355 and 412–438 of the baseline copy].

| Actuator | Input | Turn ON when (state OFF) | Turn OFF when (state ON) | Hysteresis width | Minimum dwell | Forced OFF |
|---|---|---|---|---|---|---|
| Fans (CH2) | c, φ | (v_CO2 ∧ not warming ∧ c > 1000 ppm) ∨ (v_DHT ∧ φ > 95 %) | neither condition holds, where while ON the conditions become c ≥ 800 ppm and φ ≥ 90 %; i.e. OFF when c < 800 ppm **and** φ < 90 % | 200 ppm; 5 % RH | 30 s between changes | at once if CO2 and DHT22 are both invalid |
| Humidifier (CH1) | φ | φ < 85 % | φ ≥ 90 % | 5 % RH | 30 s between changes | at once if DHT22 invalid |
| Cooler (CH4 → 30 A relay) | θ_ctrl | θ_ctrl > 24.0 °C | θ_ctrl ≤ 21.0 °C | 3.0 K | 180 s ON and 180 s OFF | at once if θ_ctrl undefined (both temperature sensors invalid) |
| Pump (CH3) | m | v_soil ∧ m < 60 % ∧ (no pulse yet since boot ∨ time since last pulse ≥ 600 s) | after the pulse length T_p = 5 s | — (pulse) | 600 s lockout between pulses (RAM only) | — |

In compact form, with H(·) the hysteresis relay of Eq. 4.15:

> u_fan = H(c; 1000, 800)·v_CO2·w ∨ H(φ; 95, 90)·v_DHT, where w = 1 only after the 180 s warm-up  (Eq. 4.16)
>
> u_hum = H̄(φ; 85, 90)·v_DHT (H̄: "switch on when low")  (Eq. 4.17)
>
> u_cool = H(θ_ctrl; 24.0, 21.0), forced 0 if θ_ctrl undefined  (Eq. 4.18)
>
> u_pump: pulse of T_p = 5 s when m < 60 % and the 600 s lockout has expired  (Eq. 4.19)

**Delivered water per pulse** is Q_pump · T_p, where the pump's delivered flow at the installed head is [TO FILL: measure]. The maximum AUTO watering rate is therefore one 5 s pulse per 600 s, i.e. a pump duty of at most 5/600 = **0.83 %** [computed], or 144 pulses per day if the casing always reads dry (which is exactly what happens with a probe out of the casing; finding X1/08, Table 5).

## 4.5.4 Operating modes

**Table 4-E. Mode state machine** [firmware; findings in `08-control-sim/docs/findings.md` and `opus-fidelity-check.md`].

| From | Event | To | Effect |
|---|---|---|---|
| (power-up) | `setup()` | AUTO | all relays written OFF before the pins become outputs; CO2 ABC-off command sent; t_boot = now |
| AUTO | serial line `A` | AUTO | — |
| AUTO | any other complete serial line (including `F1`, `H0`, `C1`, `P5`, unknown text or line noise) | MANUAL | control law stops; relay states stay as last set; the command is executed if recognised |
| MANUAL | serial line `A` | AUTO | control law resumes from the current relay states |
| MANUAL | — | MANUAL | no timeout; pump pulse timer still runs; sensor faults do **not** switch loads off (finding 01) |

The proposals in `09-firmware-review` (Table 5) would change the third row (explicit `M`, ignore unknown lines) and add a 15 min manual timeout; they are not compiled or tested.

## 4.5.5 Sensor validity rules

**Table 4-F. Validity rules used by the control law** [firmware].

| Sensor | Valid reading | Becomes invalid when | Effect on control |
|---|---|---|---|
| DHT22 | not NaN, 0 ≤ RH ≤ 100 %, −40 < T < 80 °C | 3 consecutive failed reads (≈ 15 s); the last good value is used in between (X5) | humidifier forced OFF; fan RH term dropped; cooler falls back to DS18B20 |
| DS18B20 (each) | not disconnected, ≠ 85.0 °C (power-on value), −55 < T < 125 °C | no probe valid in a read cycle (bus re-scanned every 10 s) | used only as cooler fallback |
| MH-Z14A | correct header (0xFF 0x86), checksum OK, 0–10 000 ppm | 3 consecutive bad or missing replies; also ignored during the 180 s warm-up | fan CO2 term dropped |
| Soil probe (each) | raw ≥ 50 counts | raw < 50 (power or wiring fault). **An open probe or a probe in air reads about 4095 = 0 %, which is treated as valid and "dry"** (X1) | pump disabled only if both probes read < 50 |

## 4.5.6 Stage-dependent targets of the brief (not implemented)

The firmware uses one fixed set of thresholds for the whole run. The 4 December brief requires stage-dependent targets switched by an RTC day counter and an override button, and corrects its own earlier design to have two CO2 threshold sets [brief]. For completeness the brief's targets are tabulated; **no code implements them**, and they conflict with the later single 18–25 °C range (Section 3, Appendix E).

**Table 4-G. Stage targets in the 4 December brief** [brief].

| Stage (days) | Air/casing temperature | RH | CO2 | Fans |
|---|---|---|---|---|
| Case run (d0–7) | 24–25 °C | 90–95 % | high wanted (5 000–15 000 ppm) | OFF |
| Pinning (d7–10) | drop to 16–18 °C (the drop triggers pinning) | [not stated separately; 85–95 % bounds below] | < 1 000 ppm | continuous |
| Fruiting (d10–17) | 16–22 °C | 85–92 % | 800–1 500 ppm | intermittent |
| All stages | — | < 85 % aborts pins; > 95 % causes condensation and blotch | — | — |

Two engineering consequences, both stated in project files: (i) with the firmware's fan rule (ON above 1000 ppm), the case-run stage would vent continuously and fight colonisation [brief, correction to Phase 5]; (ii) "continuous" fans in pinning would remove far more moisture than the atomiser can replace (one 80 mm fan ≈ 790 ACH) [hw-file, design review item 3], so the review recommends CO2-driven bursts in every stage. A stage-aware law would replace the constants in Table 4-D by stage-indexed values (θ_on(s), θ_off(s), c_on(s), c_off(s)) with s = f(RTC day, override); its design is [TO FILL].

---

## 4.8.1 Failure-mode and effects analysis (FMEA)

Severity (S), occurrence (O) and detection (D) are rated 1–10 by the author of this section from the project files; they are **qualitative judgements, not measured rates**. RPN = S × O × D. "Mitigation in design" lists only measures recorded in project files; "Status" says whether it exists in the build or code.

**Table 4-H. FMEA of the sensor/control board and loads** (current build, 16 December 2026).

| # | Item / function | Failure mode | Effect on crop or safety | Cause | S | O | D | RPN | Mitigation in design | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| F1 | Soil probe | Probe out of casing or AO wire broken reads "dry" (≈ 4095) | Pump pulses every 10 min without limit; casing waterlogged; reservoir emptied; pump runs dry | Only raw < 50 is treated as a fault (X1) | 8 | 4 | 7 | 224 | Proposal 08: stop after 3 pulses without a rise | Proposal only, not compiled |
| F2 | Controller | Repeated resets (brown-out, relay noise on 5 V) | Extra pump pulse at every boot (R2); cooler relay cycled; CO2 control disabled if resets < 3 min apart (X2) | Lockout and warm-up held in RAM | 7 | 4 | 6 | 168 | Proposals 02, 04, 09; RTC would allow persistent timers | Proposals only |
| F3 | Serial link | Line noise or any non-`A` line enters MANUAL | All automatic control stops indefinitely; no sensor cutoffs | Parser design (R1/finding 01) | 8 | 3 | 7 | 168 | Proposal 01: explicit `M`, 15 min timeout | Proposal only |
| F4 | Peltier cooler | Relay contact welds ON | Chamber driven towards the balance temperature (≈ 10 °C with fan and 5 cm XPS, Table 4) → crop chilled; 15–16 A continuous | Contact wear, inrush | 7 | 2 | 5 | 70 | 30 A automotive relay; 20 A fuse; 3 min min-times | Relay and fuse in schematic; not tested |
| F5 | Peltier cold side | Condensation / frost on fins | Water dripping on bed; RH lowered; ice blocks fins (≈ 0 °C without fan) | Fins below dew point (Eq. 4.11) | 5 | 8 | 4 | 160 | Cold-side fan; drip tray with drain [study] | Not built |
| F6 | Peltier hot side | Hot-side fan stops | Module overheating; cooling collapses | Fan failure; no monitoring | 6 | 3 | 8 | 144 | None recorded [TO FILL: thermal cutout] | Open |
| F7 | 12 V supply / wiring | Short circuit in the cooler path (≈ 15.5 A nominal) | Fire risk in a plastic box | Wiring fault, condensation | 10 | 2 | 3 | 60 | 20 A fuse near supply; 2.5 mm² wire [study]; supply ≥ 25 A [hw-file] | Supply label and final fuses open (status.md) |
| F8 | DHT22 | Reads saturated or fails in 85–95 % RH | Humidifier OFF (fail-safe) → RH falls; cooler falls back to DS18B20 | Condensation on sensor; never tested above 58 % except breath test | 6 | 5 | 4 | 120 | Validity check, forced OFF, DS18B20 fallback | In code |
| F9 | DS18B20 pair | Disagree by ~3 °C | Fallback control temperature biased | Placement or sensor error (21.38 vs 18.25 °C [measured]) | 4 | 5 | 6 | 120 | Mean of valid probes | In code; no reference thermometer used |
| F10 | MH-Z14A | Reads low after ABC drift or no zero calibration | Fans not run when CO2 is high | ABC re-baselining, no outdoor zero | 6 | 4 | 7 | 168 | ABC disabled over UART at boot | In code; zero calibration never done |
| F11 | Humidifier | Reservoir empty | Atomiser disc runs dry, damaged; RH falls | No float switch in current build | 5 | 5 | 6 | 150 | Float switch in the 4 Dec brief | Not in current build |
| F12 | Pump | Runs dry | Pump damage | Reservoir empty; F1 | 5 | 4 | 6 | 120 | "Keep it submerged" [hw-file]; no float switch | Open |
| F13 | Relay board | Relays energise at boot | Short burst on all loads | GPIO float during reset; active-high board | 4 | 3 | 5 | 60 | All relays written OFF before pinMode; boot-sensitive pins avoided | In code; boot test not recorded |
| F14 | Mains | Power cut | All loads off; timers reset (no RTC on sensor board) | Lebanese grid | 7 | 8 | 3 | 168 | Lead-acid backup (runtime unmeasured) | Battery runtime not measured |
| F15 | Manual commands | `C1`/`P30` bypass min-times and lockout | Peltier cycling; unlimited watering | Forced path (X3, X4) | 5 | 2 | 6 | 60 | Proposals 10, 11 | Proposals only |
| F16 | Uptime | `millis()` wrap after 49.7 days | CO2 control off for 3 min; dwell timers may block switching | 32-bit timer (X6) | 2 | 1 | 9 | 18 | Proposal 12 | Proposal only; beyond the 17-day cycle |

Highest RPN items (F1, F2, F3, F10, F14) are all software- or calibration-related and each has a written fix or check; none is closed on hardware. The ranking is a judgement to prioritise bench checks, not a reliability prediction.

---

## 4.9 Power budget

This section collects every load current that appears in the project files. **No current has been measured on the assembled system**; the relay-board coil current and the pump current are label or listing figures, and the cooler current is calculated.

**Table 4-I. Load table of the current build** (16 December 2026).

| Load | Rail | Current | Power | Duty assumption | Source | Evidence class |
|---|---|---|---|---|---|---|
| Peltier kit, 4 × TEC1-12705 in parallel, config B, 25 °C | 12 V | 15.6 A | 187 W | 48–66 % (Table above, Eq. 4.12) | thermal study | calculated |
| Peltier kit as delivered (config A) | 12 V | 14.9 A | 179 W | 84 % | thermal study | calculated |
| Hot-side fans, 4 × 80 mm | 12 V | 4 × 0.2 A = 0.8 A | 9.6 W | with cooler | thermal study (kit description) | listing |
| Cold-side fan (to be added) | 12 V | ≈ 0.2 A | ≈ 2.4 W | with cooler | thermal study | estimate |
| CO2 exchange fans, 2 × 12 V | 12 V | 2 × 0.21 A = 0.42 A | ≈ 5 W | CO2/RH driven [TO FILL] | thermal study | listing |
| Relay board coils (4 channels) | 5 V | ≈ 290 mA | ≈ 1.5 W | when channels ON | relay test report via thesis Table 12 | stated, not measured |
| Pump (SHX-150 type) | 5 V | 0.1–0.4 A | 0.5–2 W | ≤ 0.83 % (Eq. 4.19) | pump test report | label estimate |
| Humidifier (USB float type) | 5 V | [TO FILL] | ≈ 2 W | RH driven | thermal study internal-gain row | estimate |
| Sensor ESP32 (NodeMCU-32S) | USB 5 V during tests | [TO FILL] | [TO FILL] | continuous | — | — |
| MH-Z14A | 5 V | [TO FILL] | [TO FILL] | continuous | — | — |
| DHT22, 2 × DS18B20, soil probes | 3.3 V | [TO FILL] | [TO FILL] | soil pulsed | — | — |
| Camera board + 2 ESP32-CAM | 5 V (S-100-5) | [TO FILL] | [TO FILL] | off in current build | — | — |

**12 V rail peak** (cooler + all fans on together) [computed]:

> I_12,peak ≈ 15.6 + 0.8 + 0.2 + 0.42 = **17.0 A** (≈ 204 W)  (Eq. 4.20)

which matches the study's "cooler about 15.5 A + 5 fans about 1 A = about 17 A (about 200 W)" [study]. With a 25 A supply [hw-file] the margin is 25/17 = 1.47 [computed]; the supply label and its real rating are [TO FILL] (status.md). The study's 15 V case (≈ 20 A, 294 W) [study] would leave 25/20.6 = 1.2 [computed]; the study recommends 12 V.

**5 V rail** (buck converter, set to 5.00 V [measured 16 Dec, per status.md]): known contributions 0.29 A (coils) + up to 0.4 A (pump) = **≤ 0.69 A** plus the humidifier [TO FILL]; total and buck headroom are [TO FILL] (the brief lists "verify 5 V rail headroom" as open [brief]). The buck converter's rating is [TO FILL] (the XL4016 of the brief is rated "9 A" in the brief; the replacement board's part number is not recorded).

**Fuse coordination** (recorded values): 20 A cooler, 2 A fans, 2 A humidifier, 2 A pump, 1 A relay coil [hw-file / thesis 4.2]. Check against Table 4-I [computed]: cooler 15.6 A nominal → 20 A fuse at 78 % of rating; fans 0.42 A on a 2 A fuse; relay coils 0.29 A on a 1 A fuse. Inrush currents and fuse type (fast or slow) are [TO FILL]; the design review recommended slow-blow for the (former) PTC heater because of cold inrush [hw-file].

**Battery runtime.** The current build mentions a lead-acid backup with runtime not measured [hw-file]; its capacity is [TO FILL]. For the 4 December design (12 V 7 Ah [brief]):

> E_bat = 12 V × 7 Ah = **84 Wh**; usable at 50 % depth of discharge = **42 Wh** [computed; design review: 42 Wh]  (Eq. 4.21)

**Table 4-J. Battery runtime estimates** (Eq.: t = E_usable / P_load) [computed].

| Load case | P_load | Runtime at 84 Wh (full) | Runtime at 42 Wh (50 % DoD) | Source of load |
|---|---|---|---|---|
| 4 Dec design, no heating | ≈ 15 W | 5.6 h | 2.8 h | brief / design review |
| 4 Dec design, PTC at 30 % duty | 15 + 0.3 × 70 = 36 W | 2.3 h | 1.2 h | brief / design review |
| Current build, cooler running (config B) | ≈ 187–204 W | 25–27 min | 12–13 min | Eq. 4.20 |

The 4 December brief's "about 5 h" and "battery lasts ~20 min" with the Peltier module [brief] are consistent with the full-capacity column; at a safe 50 % depth of discharge the times halve. Lead-acid capacity falls at high discharge rates (Peukert effect), so the cooler row is optimistic; a correction needs the battery's datasheet [TO FILL]. **Consequence:** in the current build the battery can carry the controller and sensors through a power cut but not the cooler; the design review's mains-loss detection (shed cooler, pump and LEDs on battery) [hw-file] is not implemented [TO FILL: Ameer].

**Daily energy.** 2.3–3.8 kWh/day for the cooler [study] dominates; the non-cooler loads are [TO FILL] until the ESP32, sensor and humidifier currents are measured. The 4 December brief estimated the laptop at 15–30 W, comparable to or larger than the whole non-heating system (~15 W) [brief].

---

## 4.10 Cost estimate of the 4 December design

**This is the cost of the design described in the 4 December brief, not of the current build.** The current build (two NodeMCU-32S boards, two ESP32-CAMs, the "240 W" Peltier kit, 25 A supply, 30 A relay, 5 cm XPS) has not been costed [TO FILL]. Prices are as stated in the brief (USD; Katranji prices exclude VAT) and were not re-checked with suppliers; the brief itself says the BOM must be rebuilt from supplier replies.

**Table 4-K. Priced items in the 4 December brief** [brief; subtotal computed].

| Item | Qty | Unit price (USD) | Line (USD) | Supplier (as stated) |
|---|---|---|---|---|
| ESP32 DevKit | 1 | ~18 | 18 | Electroslab |
| ESP32-CAM + USB programmer base | 1 | ~9 + 3–4 | 12–13 | — |
| DS3231 RTC | 1 | ~7 | 7 | — |
| 8-channel relay module (C080) | 1 | 4 | 4 | Electroslab |
| MH-Z14A NDIR CO2 | 1 | ~28–30 | 28–30 | Katranji EKT_438454 |
| Resistive soil moisture module (D059) | 2 | 0.80 | 1.60 | Electroslab |
| Float switch, 25 cm | 1 | 9 | 9 | Katranji EKT_426427 |
| Override button | 1 | ~1 | 1 | — |
| PTC heater 70 W 12 V | 1 | 15 | 15 | Katranji EKT_622995 (out of stock at last check) |
| 80 mm 12 V fan | 2 | 3 | 6 | Electroslab |
| 5 V ultrasonic atomiser (incl. spare) | 2 | 2.50 | 5 | RobotPiShop |
| DC water pump, 1 m head | 1 | 4.99 | 4.99 | RobotPiShop |
| LED strip 12 V IP44 60 cm | 3 | 1 | 3 | Katranji EKT_382700 |
| SMPS 12 V 20 A | 1 | 12 | 12 | Katranji EKT_220060 |
| Lead-acid battery 12 V 7 Ah (9 Ah: 13) | 1 | 10 (13) | 10–13 | Katranji EKT_8579 |
| XL4016 buck 12 → 5 V | 1 | 5 | 5 | RobotPiShop |
| Charger 12 V (1.25 A or 2 A) | 1 | 4.99–6 | 4.99–6 | RobotPiShop / Katranji EKT_556001 |
| **Subtotal of priced lines** | | | **146.58–153.59** [computed] | |

**Unpriced electronics in the brief** (no price given; [TO FILL]): 2 × SHT31 or DHT22, DS18B20 waterproof probe, 1 m pump tubing, diffuser sheet, 10 A Schottky diode, 10 A inline fuse, 8 A heater fuse, 470 µF and 1000 µF capacitors, flyback diode, wire. The brief's own electronics total is **about USD 168** (+ about USD 8 VAT on Katranji lines) [brief]; the difference from the priced subtotal, about USD 14–21 [computed], is the brief's implied allowance for these unpriced items.

**Table 4-L. Totals as stated in the brief** [brief; arithmetic checked].

| Block | USD | Note |
|---|---|---|
| Electronics | ~168 | brief's figure |
| VAT on Katranji lines | ~8 | brief's figure |
| Substrate and consumables | ~90 = 45 compost + 15 casing + 6 foam + 4 blackout + 5 partition sheet + 15 enclosure/glands/wire | sum checks to 90 [computed]; whether these count inside the cap was to be asked of the supervisor [brief] |
| Optional solar backup | ~58 incl. VAT (100 W panel 30 + 10 A PWM controller 22) | verdict in brief: skip unless renewables are weighted |
| **Brief's estimated total** | **~266–316** | 168 + 8 + 90 = 266 [computed]; the brief's upper figure depends on consumables and optional items, and its exact composition is not itemised [TO FILL] |
| Budget cap | 400 | hard ceiling [brief] |

Against the USD 400 cap the 4 December design has a stated margin of about USD 84–134 [computed: 400 − 316 to 400 − 266]. The Peltier kit alone, discussed but not adopted in the brief, was USD 69 and would have required a larger supply, a 25 A fuse and a 30 A relay or MOSFET module [brief]; these are now in the current build, which is why requirement R9 remains "Not shown".

---

## 7.8.1 Anomaly-detector method (healthy-only proof of concept)

The healthy-only detector is a PatchCore-style nearest-neighbour patch detector. Its exact configuration was fixed in the pre-registered protocol (`15-mold-v3/07-proof-of-concept/PROTOCOL.md`, sections 2 and 4) and implemented in `code/poc_bank.py`, `poc_lib.py` and `poc_score.py`. **It uses a CNN pretrained on ImageNet and therefore departs from requirement R6 (Section 7.4).**

**Feature extraction.** Each photo x is resized to 256 × 256 (bicubic, aspect ratio not kept, no crop). A frozen ResNet-50 (`resnet50.a1_in1k`, timm, fp16, no mushroom data) gives the layer-2 and layer-3 feature maps F₂(x) and F₃(x). Each map is smoothed with a 3 × 3 average pool, F₃ is bilinearly upsampled to the 32 × 32 grid of F₂, and the two are concatenated (1 536 channels) and reduced to d = 512 channels by 1-D adaptive average pooling over the channel axis:

> f_{ij}(x) = P₅₁₂( [ AvgPool₃(F₂(x))_{ij} ; Up(AvgPool₃(F₃(x)))_{ij} ] ) ∈ ℝ⁵¹², (i, j) ∈ {1..32}²  (Eq. 7.1)

so each photo yields 1 024 patch vectors.

**Memory bank.** For a domain D, bank size N and subset seed σ, choose N healthy TRAIN photos H_{N,σ} (N = 20 and 50: `random.Random(σ).sample(...)`, σ ∈ {0..4}; N = all: every healthy TRAIN photo). The full patch set is

> P = { f_{ij}(x) : x ∈ H_{N,σ}, (i, j) } with |P| = 1 024·N  (Eq. 7.2)

The bank M ⊂ P keeps 10 % of the patches, |M| = ⌊0.10·|P|⌋, chosen by greedy k-center selection on a 128-dimensional Gaussian random projection R (random start patch and R drawn from a generator seeded with σ):

> m₁ = random element of P;  m_{t+1} = argmax_{p ∈ P} min_{m ∈ {m₁..m_t}} ‖R p − R m‖₂  (Eq. 7.3)

The bank stores the full 512-d vectors of the selected patches; the projection is used only for selection.

**Scores.** The anomaly score of a photo is the largest nearest-neighbour distance among its patches, and a cluster (specimen, scene, bag or time-lapse block) is scored by the mean of its photo scores:

> s(x) = max_{(i,j)} min_{m ∈ M} ‖ f_{ij}(x) − m ‖₂  (Eq. 7.4)
>
> S(G) = (1/|G|) Σ_{x ∈ G} s(x)  (Eq. 7.5)

**Threshold** (set only on healthy VAL clusters of the same domain). With n healthy VAL clusters and their scores sorted in decreasing order S₍₁₎ ≥ S₍₂₎ ≥ …:

> t = S₍⌊0.05 n⌋ + 1₎  (Eq. 7.6)
>
> alarm(G) = 1 if S(G) > t, else 0  (Eq. 7.7)

This targets a validation false-alarm rate of at most 5 %. For n < 20 (D-HF n = 3, D-M18K n = 2) it gives t = max healthy VAL score, which guarantees zero validation false alarms and is fragile; those domains are therefore reported, not gated (protocol section 4).

**Algorithm 7-A. Healthy-only detector (as pre-registered)**

```
INPUT  domain D, bank size N ∈ {20, 50, all}, seed σ
       healthy TRAIN photos H_D, VAL photos with labels, TEST photos (opened once)
1  H ← (N = all) ? H_D : first N of Random(σ).sample(H_D in split order, N)
2  P ← ∅
3  for x in H: P ← P ∪ { f_ij(x) for all 32×32 patches }           # Eq. 7.1
4  R ← GaussianProjection(512 → 128, seed σ)
5  M ← GreedyKCenter(R·P, size = floor(0.10·|P|), start seeded by σ)  # Eq. 7.3
6  for each VAL photo x: s(x) ← max_ij min_{m∈M} ||f_ij(x) − m||₂    # Eq. 7.4
7  for each healthy VAL cluster G: S(G) ← mean_{x∈G} s(x)            # Eq. 7.5
8  n ← #healthy VAL clusters; t ← (floor(0.05·n)+1)-th largest S(G)   # Eq. 7.6
9  for each TEST photo x: s(x) as in line 6;  for each TEST cluster G: S(G)
10 alarm(G) ← [S(G) > t]                                              # Eq. 7.7
11 report cluster AUC, recall, false alarm (Section 10.5) per (D, N, σ)
OUTPUT per-photo scores, t, metrics; run refuses to start twice (locked run)
```

**Fixed choices and what was tuned.** Backbone, layers, 256 px, 10 % greedy coreset and the 5 % threshold rule were chosen on VAL only during a prototype; TEST was opened once in the locked run (568.6 s on an RTX 3060 Laptop GPU, Section 7.8). The GPU nearest-neighbour search is not bit-deterministic, so per-photo scores may differ in the last digits between runs [protocol section 10]. Memory per bank: |M| = ⌊0.10 · 1 024 · N⌋ patches × 512 values, i.e. 2 048 patches (≈ 2.1 MB at fp16) for N = 20 [computed: 2 048 × 512 × 2 bytes = 2 097 152 bytes]; the bank precision actually stored is [TO FILL: confirm fp16 or fp32 from `poc_bank.py`].

**Relation to the brief's growth-rate idea.** Eq. 7.4 scores single photos against a healthy reference; it does not use time. The brief's primary cue — growth rate per grid cell after a baseline reset at casing — would replace M by patches from the same bed at earlier times and would score the rate of change of s per cell. That variant has not been built or tested [TO FILL].

---

## 10.5 Definitions of evaluation metrics

All metrics below are those used (or required by a pass test) in this report. For each, the source that defines or computes it is given. Clusters, not photos, are the unit of analysis for the mold studies, because photos of one specimen or scene are not independent.

### 10.5.1 Control-performance metrics (defined; not yet measured — no AUTO run log exists)

Let a log contain samples y[k] at times t_k (5 s apart in the firmware's status output), restricted to AUTO mode and to valid readings (CO2 also excludes the warm-up). These are the metrics computed by `fyplog` (`10-data-logging/docs/checks.md`).

| Metric | Definition | Pass rule used in this project |
|---|---|---|
| Time in band | f_band = (1/K) Σ_k 1[y_lo ≤ y[k] ≤ y_hi] | ≥ 0.95 of AUTO samples for 18–25 °C, 85–90 % RH, CO2 < 1000 ppm (`auto.temp_18_25`, `auto.rh_85_90`, `auto.co2_below_1000`) |
| Run length | t_K − t_1 in AUTO | ≥ 1 h for "a full run" (WARN otherwise) |
| Pull-down time | t(first sample ≤ 18 °C) − t(last sample ≥ 25 °C before it) | reported (`cooler.pulldown_25_to_18`); plan step 5 asks for 25 → 18 °C under load |
| Recovery time | time from the first sample above 25 °C to the first sample back at or below 25 °C | reported (`pulldown.time_to_band`) |
| Hold after pull-down | f_band for 18–25 °C from the recovery point onward | ≥ 0.95 (`pulldown.hold_18_25`) |
| Hysteresis conformance | every relay transition satisfies Table 4-D thresholds | no violation (`relay.fan_hysteresis`, `relay.humidifier_85_90`, `cooler.thresholds`) |
| Minimum dwell conformance | every ON and OFF period of the cooler ≥ 180 s | no violation (`cooler.min_times_3min`) |
| Pump spacing | interval between AUTO pulses ≥ 600 s, also across resets | no violation (`pump.lockout_10min`); boot pulse flagged (`pump.boot_pulse`) |
| Fail-safe conformance | load not ON for 2 consecutive samples while its sensor is ERR | no violation (`relay.failsafe_err`) |
| Actuator duty cycle | d = (1/T) ∫ u(t) dt | not a pass test; needed to check Eq. 4.12 and Table 4-J [TO FILL] |
| Switching rate | number of ON transitions per hour per relay | not a pass test; relay life check [TO FILL: relay rated cycles] |
| Energy per day | E = ∫ V·I dt over 24 h | not a pass test; needed for R9/energy efficiency [TO FILL: needs a power meter] |

### 10.5.2 Detection metrics

With TP, FP, TN, FN counted at the unit of analysis (cluster unless stated):

| Metric | Definition | Used in |
|---|---|---|
| Recall (sensitivity) | TP / (TP + FN) | Tables 9, 10, 11 |
| False-alarm rate (FA) | FP / (FP + TN), on healthy units only | Tables 8, 10, 11 |
| Precision | TP / (TP + FP) | v1 synthetic results (Section 7.2) |
| SUSPECT rate | (photos flagged SUSPECT) / (photos in the class) | Table 8 (photo check) |
| Per-class recall | recall restricted to one disease class (bacterial blotch, cobweb, dry bubble, wet bubble) | Tables 10, 11 |
| False alarms per camera-week | F / T, F = false alarms, T = observed camera-time in weeks | Table 9 (synthetic) |
| Detection delay | time from injected event onset to first alarm; median reported | Table 9 (synthetic, median 4 h) |
| Fraction of frames suppressed | frames in PAUSED_WATERING or similar / all frames | Table 9 |

**AUC (Mann–Whitney form).** For positive cluster scores {S⁺_i}, i = 1..n₊, and healthy scores {S⁻_j}, j = 1..n₋:

> AUC = (1/(n₊ n₋)) Σ_i Σ_j [ 1(S⁺_i > S⁻_j) + ½·1(S⁺_i = S⁻_j) ]  (Eq. 10.1)

i.e. the probability that a randomly chosen diseased cluster scores higher than a randomly chosen healthy one (`15-mold-v3/02-code/v3lib.auc_mw`). AUC = 0.5 is chance; it does not depend on the threshold.

**Exact binomial (Clopper–Pearson) 95 % interval** for x successes in n trials (`v3lib.clopper`):

> p_lo = B⁻¹(0.025; x, n − x + 1),  p_hi = B⁻¹(0.975; x + 1, n − x)  (Eq. 10.2)

where B⁻¹ is the inverse regularised beta function, with p_lo = 0 if x = 0 and p_hi = 1 if x = n. Used for every recall, false-alarm and SUSPECT rate.

**Exact Poisson 95 % interval for a false-alarm rate** with F events in exposure T:

> λ_lo = χ²_{0.025, 2F} / (2T),  λ_hi = χ²_{0.975, 2F+2} / (2T)  (Eq. 10.3)

For F = 0, λ_hi = −ln(0.025)/T = 3.689/T. Check against Table 9 [computed]: 3.689/2.43 = **1.52** per week, 3.689/7.29 = **0.51**, 3.689/41.29 = **0.089**, matching the reported 1.52, 0.51 and 0.09.

**Cluster bootstrap interval for AUC** (`v3lib.boot_auc`): draw B = 4 000 resamples with seed 20261218; in each, resample positive clusters with replacement (n₊ of them) and healthy clusters with replacement (n₋), recompute Eq. 10.1; the 95 % interval is the 2.5th and 97.5th percentiles of the B values. Resampling clusters, not photos, keeps correlated photos together.

**Scene-bootstrap rate difference** (Table 8, A6): the difference of SUSPECT rates between mold and no-mold scenes, with scenes resampled as above; an interval containing 0 means no detectable difference.

**Seed summary** (healthy-only detector, N = 20 and 50): for each metric, the mean, minimum and maximum over the five subset seeds; "N sufficient" requires mean AUC ≥ 0.85, worst-seed AUC lower bound ≥ 0.75, mean recall ≥ 0.75 and mean FA ≤ 0.20 (protocol section 6).

**Pre-registered gates** (cross-domain and proof of concept): AUC ≥ 0.85 with lower 95 % bound ≥ 0.75, recall ≥ 0.75, FA ≤ 0.20 (point values for the last two). All four → PASS; any fails with enough data → FAIL; too few clusters → INCONCLUSIVE; no positives → NOT_APPLICABLE.

### 10.5.3 What the metrics cannot show

Time-in-band and pull-down metrics need a real AUTO log, which does not exist. The detection metrics are computed on public photographs (or synthetic frames); none measures detection in the project's chamber. A false-alarm rate per week, the operational figure a grower would need, cannot be computed from the public data: D-M18K has no time stamps (protocol section 2).

---

## Arithmetic verification log (not for insertion)

Every [computed] value above was recomputed with `15-mold-v3/.venv/bin/python -I -c ...` (standard library `math` only; no project or received code was run). Results:

| Check | Inputs | Result | Source value | Agrees? |
|---|---|---|---|---|
| Surface area | 0.680 × 0.465 × 0.360 m | 1.4568 m² | 1.457 m² | yes |
| U values | Eq. 4.2 | 3.235 / 1.114 / 0.562 W/m²K | 3.24 / 1.11 / 0.56 | yes |
| Wall gains | Eq. 4.3 | 47.1, 80.1, 16.2, 27.6, 8.2, 13.9 W | 47, 80, 16, 28, 8, 14 | yes |
| ṁc_p | 10 ACH, 80 L | 0.268 W/K | 0.268 | yes |
| τ, t(18→25) | Eq. 4.6–4.7 | 108.7/47.4, 286.4/96.8, 498.5/133.0 min | 109/47, 286/97, 498/133 | yes |
| Peltier B, 25 °C | Eq. 4.8–4.10 | 15.6 A, 62.9 W, 187.2 W, COP 0.336 | 15.6 A, 64 W, 187 W, 0.34 | yes (1 W) |
| Peltier A, 25 °C | same | 14.9 A, 35.9 W, 178.9 W, COP 0.20 | 14.9 A, 36 W, 179 W, 0.20 | yes |
| Peltier B, 18 °C | same | 15.3 A, 52.3 W, 184.1 W | 15.3 A, 53 W, 184 W | yes |
| Peltier A, 18 °C | same | 14.7 A, 29.2 W, 176.8 W | 14.7 A, 30 W, 177 W | yes (1 W) |
| Energy/day | Eq. 4.12, cooler input only | 3.61 / 2.96 / 2.15 kWh | 3.8 / 3.1 / 2.3 | ~5–7 % low; study appears to include fans (~196–200 W) |
| Brief bare-box loss | 3 mm PP, ΔT 10 K, study film coefficients | 46.4 W (needs U = 5.15 for 75 W) | 75 W | **no** |
| Brief 10 mm foam loss | same | 24.0 W | ~22 W | approximately |
| Winter loss at 0 °C | ΔT 20 K, walls only | 94.3 / 32.5 / 16.4 W | 94 / 32 / 16 | yes |
| Battery | 12 V × 7 Ah; loads 15, 36, 187 W | 84 Wh; 5.6 h / 2.8 h; 2.3 h / 1.17 h; 27 / 13.5 min | 84 Wh; ~5 h; 1.2 h; ~20 min | yes (brief's 20 min is between full and 50 % DoD) |
| PTC | 70 W / 12 V; 22/70 | 5.83 A; 31 % | 6 A; ~30 % | yes |
| Reservoir | 72 × 465 × 300 mm | 10.04 L | 10.0 L | yes |
| Bed loss | 0.3162 → 0.2827 m² | 10.6 % | 0.316 → 0.283, 10.6 % | yes (outside dimensions) |
| Panel force | ρ g h² w / 2, h 0.30 m, w 0.465 m | 205 N = 20.9 kgf | ~21 kg | yes |
| Dew points | Magnus, Eq. 4.11 | 15.35 °C (17 °C/90 %), 20.28 °C (22 °C/90 %) | 15.3, ~20 | yes |
| Fan ACH | 63 m³/h, 80 L | 787.5 ACH; 7.6 s per 10 min for 10 ACH; 39 ACH at 5 % duty | ~790 | yes |
| Soil probe duty | 100 ms per 60 s | 0.167 %, 600× | 0.17 %, ~600× | yes |
| Poisson upper bounds | 3.689/T | 1.518, 0.506, 0.0893 per week | 1.52, 0.51, 0.09 | yes |
| Cost subtotal | Table 4-K priced lines | 146.58–153.59 USD | (brief: ~168 incl. unpriced) | n/a |
| Consumables | 45+15+6+4+5+15 | 90 USD | ~90 | yes |
| Cooler vs no-heat load | 2.2–3.8 kWh ÷ 0.36 kWh | 6.0–10.6 × | — | n/a |
