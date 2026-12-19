# Feasibility review: automated mushroom chamber (ESP32, Peltier, humidifier, CO2, camera)

Date: 19 Dec 2026. Demo: Tue 22 Dec 2026 (about 3 working days left).
Inputs read (read-only): `00-inbox-raw/` (hardware.md, plan.md, extracted firmware `automatic_control_code.ino`, `camerascode_*.ino`), `01-project-overview`, `03-status-and-progress`, `04-remaining-work`, `16-thesis/THESIS-v3.md` (chapters 3, 4, 7, 9, appendices B–C). No code was run, nothing else was edited.
Calculation script (scratch, not part of the project): `/tmp/claude-1000/s/810882995964/scratchpad/calc.py`.

Labels: **[C]** computed here, **[D]** datasheet / published source (URL given), **[S]** stated in a project file, **[A]** assumption (with reason). Nothing here was measured.

---

## 1. Verdict

| Subsystem | Verdict | One-line reason |
|---|---|---|
| Sensing (DHT22, 2×DS18B20, soil, MH-Z14A) | **Feasible with changes** | Works on the bench; DHT22's ±5 % max error equals the whole 85–90 % RH band, CO2 never zero-calibrated. |
| Control firmware (on/off + hysteresis) | **Feasible with changes** | Control law is sound for the time constants; three known faults (MANUAL lock, boot pump pulse, dry-probe pumping) must be patched or demoed around. |
| Relay board + loads switching | **Feasible** (fans, pump, cooler via 30 A relay) / **Feasible with changes** (humidifier) | Ratings are adequate; the USB "centre-button" humidifier probably will not start when relay power is applied. |
| Peltier cooling (4×TEC1-12705, 12 V) | **Feasible with changes** | ~60–90 W of cooling vs a 17–33 W sensible load (5 cm XPS) — enough, *if* the lid is insulated, the hot side stays ≤ ~55–60 °C and the supply/fuse are sized for ~23 A start current. |
| Humidity holding (85–90 % RH) while cooling | **Feasible with changes (highest physics risk)** | Cold fins sit 4–10 K below dew point; potential condensation of the order of 100 g/h exceeds what a small USB atomiser supplies [A]. |
| CO2 ventilation | **Feasible** | Required 3–27 ACH [C] is far below one 80 mm fan's ~790 ACH; burst control is right. |
| 12 V / 5 V power, fusing, wiring | **Feasible with changes** | 20 A cooler fuse is at/below the cold-start current; supply rating unknown. |
| Battery backup carrying the cooler | **Not feasible as designed** | 7 Ah lead-acid runs the cooler 12–27 min (thesis Table 13 agrees). Shed the cooler on battery. |
| Camera board (2×ESP32-CAM over UART) | **Feasible with changes** | Pins fine; lid fogs below ~20 °C room temperature [C]; no controlled lighting in the current part list. |
| Mold detection that actually works in this box | **Not feasible as designed (by Tuesday, or with current evidence)** | No method has been validated on the box's camera; v2.2 shows no discrimination on real photos (thesis §7.6–7.9). Feasible only as a *pipeline demo*. |
| Wi-Fi reporting | **Feasible with changes** | No firmware exists (only a laptop mock); ESP32 can do it, pins are Wi-Fi-safe. Not realistic to finish *and test* by Tuesday alongside the rest. |
| Electrical safety (mains, water) | **Feasible with changes** | Standard fixes (enclosed PSU, earth, RCD, drip loops, no breadboard for power) — cheap but not yet documented as done. |
| Cost (USD 400 cap) | **Borderline** | Estimated ~USD 350–420 incl. consumables [C from brief prices]; current build never costed. |
| Schedule (demo 22 Dec) | **Feasible for a reduced demo only** | Climate AUTO demo with sensors+fans+pump(+humidifier if fixed)+one cooler power test is achievable; a grow cycle, validated mold detection and battery claims are not. |

**Whole project: FEASIBLE WITH CHANGES as an engineering prototype; NOT FEASIBLE as "proven" by 22 Dec.** The physics closes with margin once the lid is insulated and the hot side is kept cool; the hard blockers are integration evidence (no closed-loop run under load), humidity holding while the Peltier runs, and a mold detector that has never seen the box.

---

## 2. Thermal: heat load vs Peltier capacity

### 2.1 Ambient assumptions
- Beirut December: mean high ~17 °C, low ~9–11 °C, RH 63–73 % [D: https://weatherspark.com/y/99217/Average-Weather-in-Beirut-Lebanon-Year-Round , https://weather2travel.com/lebanon/beirut/climate/]. July max ~30 °C, RH ~65 % [D: same sources]. 35 °C is the thermal study's design ambient [S] and is a reasonable worst case for an unconditioned room in summer.
- Demo room on 22 Dec: indoor lab assumed 18–22 °C [A].

### 2.2 Sensible heat gain [C]
Box 680×465×360 mm, A = 1.457 m², film coefficients and PP as in thesis Eq. 4.2 (reproduced: U = 3.235 W/m²K bare, 0.562 W/m²K with 5 cm XPS — I agree with Table 4). Internal gain 14 W kept as the study's allowance.

| Outside / inside (°C) | 5 cm XPS all round, 10 ACH (W) | Lid **bare** (camera view), 39 ACH (W) |
|---|---|---|
| 25 / 22 | 17 | 22 |
| 30 / 22 | 23 | 36 |
| 35 / 25 | 25 | 41 |
| 35 / 22 | 28 | 49 |
| 35 / 18 | 33 | 60 |

The lid is 0.316 m² (22 % of the area). Plan step "camera looks down through the clear lid" implies the lid is at least partly uninsulated — this roughly doubles the wall term. **The thesis (§4.4, Table 3) assumes all six faces insulated; that is not consistent with the camera design.**

### 2.3 Peltier capacity at realistic hot-side temperatures [C from D]
Module parameters derived from the HB TEC1-12705 datasheet (Qmax 43 W, ΔTmax 66 K, Imax 5.3 A, Vmax 14.2 V at Th = 25 °C) [D: https://datasheetspdf.com/pdf/634367/HB/TEC1-12705/1 ; seller ratings vary 30–57 W Qmax, see https://akademi.robolinkmarket.com/Data/EditorFiles/PDF/TEC1-12705.pdf]. Derived S = 47.6 mV/K, R = 2.09 Ω, K = 0.444 W/K (thesis uses 51.3 mV/K, 2.38 Ω, 0.438 W/K — same order).

Four modules in parallel at 12 V:

| Hot side Th | Cold side Tc | Total current | Cooling Qc | Input | COP |
|---|---|---|---|---|---|
| 40 °C | 10 °C | 20.3 A | 113 W | 243 W | 0.46 |
| 50 °C | 10 °C | 19.4 A | 92 W | 232 W | 0.40 |
| 60 °C | 10 °C | 18.4 A | 71 W | 221 W | 0.32 |
| 65 °C | 10 °C | 18.0 A | 61 W | 216 W | 0.28 |
| 65 °C | 5 °C | 17.5 A | 46 W | 210 W | 0.22 |
| start, ΔT = 0 | | **23.0 A** | — | 276 W | — |

Reading: capacity is very sensitive to the hot-side temperature. At Th = 65 °C (study's value at 35 °C ambient) capacity ≈ 46–61 W, i.e. ~2× the fully insulated load and only ~1–1.2× the bare-lid load at 35 °C. Holding Th ≤ 55 °C (better hot-side sinks/fans) gives ~80–90 W. COP 0.2–0.45 is realistic for this class. **Conclusion: cooling is feasible in Lebanon up to ~35 °C ambient with 5 cm XPS including the lid (a small window only for the camera), not with a bare lid at 35 °C.** In the December demo room (≤ 22 °C) the load is ~15–20 W and the cooler will run at low duty.

Disagreement: thesis §4.7 Table 12 / Eq. 4.9 takes 15.6 A as the cooler current. That is the steady-state value; **at switch-on with both sides at room temperature the four modules draw 4×12/R ≈ 20 A (thesis R) to 23 A (datasheet R)** [C], dropping as ΔT builds over minutes. Every 3-minute minimum-ON cycle starts at this current.

### 2.4 No heater
In December nights an unheated lab can be 11–15 °C [A from climate data]. With 5 cm XPS (UA + vent ≈ 1.1 W/K) and a realistic metabolic heat of 2–7 W [C, §4 below] the box sits only ~2–6 K above the room, so it can drop below 18 °C. A Peltier can heat by reversing polarity (DPDT relay) — a USD 2–3 fix — or add a 20–40 W resistor/PTC heater on its own fused relay channel (CH5 is free). Thesis §4.4 already notes the gap; I agree.

---

## 3. Condensation, dew point and humidifier water rate

Dew points [C, Magnus]: 18 °C/85 % → 15.4 °C; 22 °C/90 % → 20.3 °C; 25 °C/90 % → 23.2 °C (agree with thesis Table 6). Cold fins at 5–15 °C are always below dew point → the cooler **always** condenses.

**Condensation rate (order of magnitude) [C, airflow A]:** with an assumed 20 m³/h cold-side fan and air leaving the fins saturated at 12–16 °C, condensate is **86–149 g/h**, latent 59–102 W — i.e. potentially more than the whole cooling capacity. In practice it self-limits: RH falls until condensation equals humidifier + casing evaporation.

**Energy vs water — disagreement with thesis §4.4.1 ("the latent load this adds is not included in Table 3"):** inside a closed box, the water cycle mist → evaporate → condense on fins → drain is energy-neutral for air temperature: the ultrasonic mist's evaporation cools the air by the same latent heat the fins later remove. The net latent load on the cooler is only the *ventilation* term, and with Lebanese December air it is **negative** (the box acts as an evaporative cooler):

| Incoming air | Vent | Humidifier water to replace vent loss | Latent effect |
|---|---|---|---|
| Lab 20 °C / 50 % [A] | 10 ACH | 7 g/h | 5 W cooling |
| Lab 20 °C / 50 % [A] | 39 ACH | 29 g/h | 20 W cooling |
| Beirut July 30 °C / 65 % | 39 ACH | −9 g/h (moisture enters) | 6 W load |

So the real problem is **water supply, not energy**: while the Peltier runs, the humidifier must supply tens to ~100 g/h. Small USB "float" humidifiers are typically sold with outputs of a few tens of mL/h [A — no datasheet for the actual device in the files; measure it: weigh the reservoir over 1 h]. **Expect RH to sag below 85 % during cooler ON periods**; the firmware will then run the humidifier continuously. Cheapest fixes: (1) raise the cold-side fin temperature (lower cold-side fan speed is wrong — instead increase fin area / run the Peltier at lower voltage, e.g. 9–10 V, which raises COP and Tc); (2) use a 24 V / 5 V ultrasonic atomiser module with ~100–300 mL/h class output [A, verify listing]; (3) duct the fins so condensate drains outside the bed (drip tray + tube to an outside bottle) — required in any case (FMEA F5).

**Lid fog [C]:** bare PP lid, inside 22 °C / 90 %: inner-surface temperature = 20.7 °C at room 20 °C (just clear of the 20.3 °C dew point), 19.4 °C at room 18 °C (**fog**), 17.5 °C at room 15 °C (**fog**). In a December room the camera view through the lid will fog intermittently. Fixes: double-glazed camera window (two PP/acrylic sheets with an air gap, raises inner surface ~2 K), a 0.5–1 W resistive film/resistor heater around the window on the 5 V rail, or take the photo with the lid lifted on a schedule. Thesis §4.3 does not address this; plan.md lists a "lid fogging test" only.

---

## 4. CO2 ventilation vs heat load [C from D]

Published respiration of *A. bisporus*-colonised compost: 1.2–2.6 µmol CO₂ h⁻¹ g⁻¹ (lab, spawn-run phase) [D: https://edepot.wur.nl/537225 — Environmental Microbiology 23(1) 2021]. Cropping-stage values may be higher; I found no cropping figure. Ventilation to hold 1000 ppm against ~420 ppm outside (Δ580 ppm):

| Substrate | Fresh air needed | ACH (80 L) | Metabolic heat (467 kJ/mol CO₂) |
|---|---|---|---|
| 5 kg | 0.25–0.54 m³/h | 3–7 | 0.8–1.7 W |
| 10 kg | 0.50–1.09 m³/h | 6–14 | 1.6–3.4 W |
| 20 kg | 1.0–2.2 m³/h | 13–27 | 3.1–6.7 W |

The study's 10 ACH and 5 W metabolic allowance are consistent with ~10 kg of substrate (I agree with §4.4.1 apart from the duty-cycle point it already makes). Ventilation heat: 0.27 W/K at 10 ACH → ≤ 5 W at 35 °C [C]; even at 27 ACH ≤ 13 W. **One 80 mm fan (~63 m³/h [S, brief]) gives ~790 ACH, i.e. 30–250× too much flow if run continuously**: CO2-burst control (as in the firmware, 30 s minimum dwell) is right; a 30 s burst exchanges ~6.5 box volumes and will drop RH sharply — expect fan → RH dip → humidifier ON coupling (thesis §4.5, agreed). Cheapest fix: drive the fans at reduced voltage (e.g. 7 V via a resistor or a 5 V supply) or one fan only.

---

## 5. Power, supply, fuses, wire

### 5.1 12 V budget [C/S]
| Load | Current |
|---|---|
| Peltier ×4, start | 20–23 A [C] |
| Peltier ×4, steady | 15.6–18.4 A [C, Th 50–65 °C] |
| Hot-side fans 4×80 mm | 0.8 A [S] |
| Cold-side fan | ~0.2 A [S estimate] |
| Exchange fans 2× | 0.42 A [S] |
| Automotive relay coil | ~0.15 A [A, typical 12 V 30 A relay, ~80 Ω coil — check label] |
| **Worst case (cooler start + all fans)** | **≈ 22–25 A, ~270–300 W** |

**Supply:** ≥ 30 A / 360 W at 12 V is the minimum sensible rating (thesis §4.7 says ≥ 25 A, margin 1.47 at steady state — at cold start the margin is ~1.0–1.1; **I disagree that 25 A is adequate**). Do not adjust the PSU to 15 V (current and heat rise, COP falls).
**Cooler fuse:** 20 A (thesis §4.2, §4.6) is at or below the start current. Blade fuses carry their rating continuously but a 20 A fuse at 20–23 A for minutes each cycle will age/nuisance-blow. **Use a 25 A blade fuse with ≥ 2.5 mm² (ideally 4 mm²) wire for the cooler run.** 2.5 mm² Cu, 1 m each way at 21 A: 0.29 V drop, 6 W loss [C] — acceptable for short runs only; keep the cooler loop ≤ 1 m and use ring/fork terminals, not screw-into-breadboard.
**Small loads:** 2 A fuses for fans/pump/humidifier are fine (each < 0.5 A). Add a 1 A fuse on the 5 V buck input.

### 5.2 5 V rail [C/S/A]
Relay coils 4 × 71 mA = 0.29 A [D: SRD-05VDC-SL-C coil 0.36 W at 5 V → 71 mA, https://www.lcsc.com/product-detail/_Ningbo-Songle-Relay-_C35449.html], pump 0.1–0.4 A [S], USB humidifier 0.3–0.5 A [A, measure], sensor ESP32 incl. Wi-Fi peaks ~0.25–0.5 A [A], MH-Z14A ≤ 0.15 A [A]. **Total ≈ 1.2–1.8 A.** A generic LM2596 buck (often sold "3 A") is comfortable only to ~2 A without a heatsink [A]; buck rating is unrecorded. The cameras are on the separate S-100-5 (5 V 20 A) — oversized but fine. Do not back-feed USB and VIN together (hardware.md, agreed).

### 5.3 Battery (not feasible as designed)
84 Wh 7 Ah lead-acid: cooler 12–27 min, controller-only many hours (thesis Table 13 agreed). Fix: battery feeds only the 5 V/ESP32 rail through a diode-OR; cooler/pump/humidifier on mains only.

---

## 6. Relays, flyback, pump

- **SRD-05VDC-SL-C contacts: 10 A @ 30 VDC** [D: https://www.datasheetcafe.com/srd-05vdc-sl-c-datasheet-pdf/]. Fans (0.42 A), pump (≤ 0.4 A), humidifier (≤ 0.5 A) and the automotive-relay coil (~0.15 A) are all < 5 % of rating → feasible. The Peltier must **never** go through this board — correctly routed via a 30 A automotive relay (thesis §4.6, agreed). 20–23 A DC through a 30 A relay at 12 V resistive load: feasible.
- **Flyback:** 1N4007 across the pump motor and across the 12 V relay coil is correct (slow recovery is irrelevant at these switching rates; 1N5819 also fine — Appendix B item 4 is not a real conflict). Diodes across brushless 12 V PC fans are harmless but unnecessary; the essential point is polarity (stripe to +). The SRD coils already have on-board diodes on these modules [A, typical — check board].
- **3.3 V drive of a 5 V opto board** with the jumper in HIGH-trigger: tested PASS 11 Dec [S]. During reset GPIO18/19/23/25 float; add 10 kΩ pull-downs on the four IN lines (USD 0.10) so relays cannot chatter at boot (FMEA F13).
- **Pump:** small 5 V submersible, 60–300 cm head [S]. At a 5 s pulse per 10 min the duty is 0.83 % — the pump is not stressed; the risks are dry-run (no level sensor, F12) and over-watering from a dry/displaced probe (F1). Cheapest fix: a float switch in series with the pump supply (USD 2–9, brief priced 9) and a "max 3 pulses without a soil-reading rise" rule (proposal 08). Measure delivered mL per pulse once (cup + scale) — required to justify watering.

---

## 7. ESP32 pins, strapping pins, peripherals

Strapping pins on classic ESP32: GPIO0, 2, 5, 12, 15; ADC2 (GPIO0, 2, 4, 12–15, 25–27) is unusable for analog while Wi-Fi is on [D: https://docs.espressif.com/projects/esptool/en/latest/esp32/advanced-topics/boot-mode-selection.html , https://github.com/espressif/esp-idf/blob/1b42fee4f0c/docs/en/api-reference/peripherals/gpio.rst].

**Sensor board (NodeMCU-32S, WROOM-32, no PSRAM):** 27 DHT22, 33 DS18B20, 34/35 soil (ADC1, input-only — correct choice, Wi-Fi-safe), 26 soil power, 16/17 UART2 CO2, 18/19/23/25 relays. **No strapping pin used; no ADC2 analog read; GPIO16/17 are free because the module has no PSRAM. No pin conflict found.** Notes: GPIO26 sourcing the soil probes is fine (a few mA) [A]; the DHT library disables interrupts during reads and can fail more often with Wi-Fi active — the 3-fail rule tolerates this. Free pins for additions: GPIO4, 13, 14, 21, 22, 32 (avoid 0/2/5/12/15).

**Camera controller (NodeMCU-32S):** 16/17 Serial2 → CAM1, 25/26 Serial1 → CAM2, 21/22 I²C DS3231. **No conflict.** (Serial1's default pins 9/10 are flash pins; the code remaps them explicitly — correct.)

**ESP32-CAM (AI-Thinker):** the camera firmware uses `Serial` (U0, GPIO1/3), shared with the boot ROM log and programming; the controller skips boot text [S]. GPIO0 must not be held low at boot (hardware.md, agreed). Known risk: ESP32-CAM brown-out on long/thin 5 V leads — use short leads and a 470–1000 µF capacitor at each module [A, common practice].

**UART throughput [C]:** 115 200 baud ≈ 11.5 kB/s → the bench images (8–11 kB) take ~1 s; a full-detail VGA JPEG (~30–40 kB [A]) ~3–4 s. Adequate for one photo per hour. Note the bench images are small for VGA at quality 12 — check they are not QVGA (firmware falls back to QVGA if PSRAM is not found).

---

## 8. Camera limits for mold detection

- OV2640 at VGA 640×480 [S]. With an assumed ~66° diagonal lens [A, common AI-Thinker lens] at ~0.36 m, the view spans ~0.47 m diagonal → **~0.6–0.75 mm/pixel**. The v2.2 alarm area of 600 mm² ≈ 1 000+ pixels, so a 2–3 cm patch is geometrically resolvable; mm-scale early spots (dry bubble) are not. One camera does not cover the 680 mm length; two cameras or a higher frame size (SVGA/XGA) are needed for full coverage.
- **Blocking problems for real detection:** lid fog (§3), no controlled lighting in the current part list (brief had LED strips; hardware.md does not), auto white balance shifts change flagged cells 2–4× (thesis §7.6), condensation droplets on the lid mimic white spots, and no chamber photo has ever been used to tune or test any method (thesis §7.9 — agreed).
- **Verdict:** the camera hardware is adequate for *coarse* (cm-scale) growth tracking under fixed light with AWB/AE locked; the *detection claim* is not feasible on current evidence. For Tuesday, present it as a pipeline + public-data study with the honest NOT PASSED verdicts (as the thesis does).

---

## 9. Electrical safety (mains, water)

Required before the demo (all cheap):
1. Open-frame 12 V and S-100-5 supplies inside a closed, ventilated enclosure; IEC inlet with fuse + switch; **protective earth to the PSU earth terminal**; cable strain relief. No exposed 230 V screw terminals on the bench.
2. Plug the rig into an RCD/GFCI-protected socket (30 mA) — water and a mains device on the same table [A, standard practice].
3. All mains and power electronics **outside and above** the box; drip loops on every cable entering the box; ESP32, relay board and buck outside the humid volume (90 % RH + condensate will corrode exposed boards).
4. Nothing above ~1 A through breadboard strips: the cooler path (20–23 A) must be on terminals/ring lugs with the fuse within ~10 cm of the supply.
5. Peltier hot side: fan failure lets the hot side run away (FMEA F6, open). Fix: wire the hot-side fans directly in parallel with the Peltier after the 30 A relay (they cannot be off while it is on) and put a **normally-closed bimetal thermostat (e.g. 60–70 °C, KSD9700 type)** on the hot sink in series with the automotive-relay coil (~USD 1) [A].
6. Condensate: drip tray + drain tube out of the box (F5).

Low-voltage side (12 V / 5 V) is SELV and acceptable once fused.

---

## 10. Cost (USD 400 cap) [C from S]

Brief's priced subtotal 146.58–153.59 [S, thesis Table 14]. Adjust to the current build: − PTC heater 15; + Peltier kit 69 [S]; + second NodeMCU-32S 18 [S unit price]; + second ESP32-CAM 12–13 [S]; + 30 A relay, 25 A fuse holder, 4 mm² wire, XPS, larger 12 V supply: unpriced [estimate USD 30–50, A]. Electronics ≈ USD 260–290; with the brief's ~USD 8 VAT and ~USD 90 substrate/consumables ≈ **USD 360–390**. **Borderline; within the cap only if consumables are excluded or the second camera/board is dropped.** R9 remains "not shown" until a real receipt list exists (agree with thesis §4.8).

---

## 11. Schedule to Tue 22 Dec

Feasible (≈ 2.5 days, one hardware step at a time as Ameer requires):
- Sat–Sun: fans load test; humidifier load test (check button behaviour first); fit fuses; AUTO run ≥ 2 h with fans + humidifier + pump logged (log tool exists).
- Mon: cooler power-on with a clamp meter (expect ~20–23 A at switch-on, ~16–18 A after minutes); 1–2 h pull-down 25 → 21 °C (model predicts ~107–118 min to 18 °C); photograph the fuse/relay temperatures; one camera capture through the lid.
- Tue: demo AUTO + logged graphs + mold pipeline on public data + Wi-Fi mock.

Not feasible by Tuesday: a grow cycle, a validated mold detector, Wi-Fi firmware tested on hardware, battery runtime, CO2 zero calibration outdoors (needs 20 min outside — actually cheap, do it if possible).

---

## 12. Top risks and cheapest fixes

| # | Risk | Likelihood / impact | Cheapest fix | Cost |
|---|---|---|---|---|
| 1 | USB "centre-button" humidifier does not start when powered by the relay | High / R2 fails | Test now; if so, bridge the button (solder) or swap for a bare 5 V/24 V atomiser module | USD 0–5 |
| 2 | Cooler start current 20–23 A on a 20 A fuse / unknown-rating PSU | High / nuisance trips or PSU shutdown mid-demo | 25 A fuse, ≥ 30 A PSU, or run the Peltier at ~10 V (less current, higher COP) | USD 0–20 |
| 3 | RH cannot be held while cooling (condensation > humidifier output) | High / R2 | Drain condensate; larger atomiser; reduce Peltier voltage; accept RH sag in the demo and show it honestly | USD 0–10 |
| 4 | Hot-side fan failure → Peltier runaway | Low / damage, fire risk | Fans hard-wired with Peltier + NC 60–70 °C thermostat in relay-coil line | USD 1 |
| 5 | Mains open-frame PSU near water | Medium / shock | Enclosure, earth, RCD socket | USD 5–10 |
| 6 | Bare lid: heat gain ×2 and fog | High / R1 margin at 35 °C, camera useless < 20 °C room | Insulate lid except a double-glazed camera window | USD 2–5 |
| 7 | Serial noise → MANUAL mode freezes control (F3) | Medium / silent loss of control | Apply proposal 01 or keep USB serial disconnected/idle during demo | USD 0 |
| 8 | Pump floods bed if probe dries/displaced (F1) | Medium | Float switch + 3-pulse limit | USD 2–9 |
| 9 | DHT22 at 85–90 % RH (±5 % max) | High / control in-band uncertain | Salt check (saturated NaCl ≈ 75 % RH) or SHT3x/SHT4x-class sensor | USD 0–8 |
| 10 | No heater for cold December nights | Medium | Reverse Peltier polarity with a DPDT relay, or small resistor heater on CH5 | USD 2–5 |
| 11 | Mold detection unproven on the box | Certain | Present as pipeline + honest public-data verdicts; fix light + AWB/AE lock | USD 3 (LED strip) |

---

## 13. Where I disagree with THESIS-v3

| Section | Thesis says | This review |
|---|---|---|
| §4.4 Table 3 / §4.4.1 Eq. 4.1–4.2 | All faces insulated with 5 cm XPS | The lid must stay partly clear for the top camera (plan.md); with a bare lid the wall gain roughly doubles (25 → 41 W at 35/25 °C). State which case applies. |
| §4.4.1 (dew point para) | Condensation adds a latent load "not included in Table 3" | In a sealed box the mist→condense cycle is energy-neutral; net latent load is the ventilation term only, which is *negative* (cooling) in Lebanese winter air and ~+6 W in humid summer air. The real consequence is a **water-rate** problem for the humidifier (tens to ~100 g/h while cooling), not an energy one. |
| §4.4.1 Peltier capacity | Single operating point Th = 65 °C | Capacity ranges 46–113 W over Th 40–65 °C [C]; hot-side temperature is the dominant design variable and should be stated as a requirement (≤ 55 °C). |
| §4.7 Eq. 4.9, Table 12 | Cooler current 15.6 A; 25 A supply margin 1.47; 20 A fuse at 78 % | Cold-start current 20 A (thesis R) – 23 A (datasheet R); margin on 25 A ≈ 1.0–1.1; 20 A fuse undersized for repeated starts. Recommend 25 A fuse, ≥ 30 A supply. |
| §4.2 / Table 2 | Humidifier "USB ultrasonic, 5 V" on a relay | Device is a USB float type with a centre button (hardware.md); such units commonly need a button press after power-on [A] — untested; potential blocker for R2. |
| §4.3 | Camera through clear lid; fog not analysed | Lid fogs when the room is below ~20 °C at 22 °C/90 % inside [C] — the normal December condition. |
| Appendix B item 4 | 1N4007 vs 1N5819 listed as an unresolved conflict | Both are adequate for this duty; not a real conflict. |
| §4.6 / Table 11 F6 | Hot-side fan failure, mitigation "none recorded" | Agree it is open; add the USD 1 thermostat + hard-wired fans. |

Points I independently reproduce and **agree** with: U-values and Table 4; dew points (Table 6); battery runtimes (Table 13); air-change inconsistency (10 vs ~39 ACH); DHT22 accuracy vs band (§4.5); "no requirement R1–R3 shown" (§9.4); mold verdicts (§7.7–7.9).

---

## Sources
- HB TEC1-12705 datasheet: https://datasheetspdf.com/pdf/634367/HB/TEC1-12705/1 ; copy: https://akademi.robolinkmarket.com/Data/EditorFiles/PDF/TEC1-12705.pdf
- Songle SRD-05VDC-SL-C: https://www.datasheetcafe.com/srd-05vdc-sl-c-datasheet-pdf/ ; https://www.lcsc.com/product-detail/_Ningbo-Songle-Relay-_C35449.html
- ESP32 strapping / ADC2: https://docs.espressif.com/projects/esptool/en/latest/esp32/advanced-topics/boot-mode-selection.html ; https://github.com/espressif/esp-idf/blob/1b42fee4f0c/docs/en/api-reference/peripherals/gpio.rst
- A. bisporus compost respiration: https://edepot.wur.nl/537225
- Beirut climate: https://weatherspark.com/y/99217/Average-Weather-in-Beirut-Lebanon-Year-Round ; https://weather2travel.com/lebanon/beirut/climate/
