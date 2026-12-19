# Cheat sheet: key numbers

**Targets:** 18–25 °C · 85–90 % RH · CO2 < 1000 ppm · USD 400 cap · 80 L box (680×465×360 mm) · ~17-day cycle

**Control (from code):** cooler on >24, off ≤21 °C, 180 s min · humidifier on <85, off ≥90 % · fans on >1000 ppm or RH >95 %, off <800 ppm and RH <90 % · pump 5 s if soil <60 %, 600 s lockout

**Power and thermal (CALCULATED):** cooler ~15.6 A / 187 W · all on ~17 A / 204 W · 2.2–3.8 kWh/day · 7 Ah battery with cooler 25–27 min (12–13 at 50 %) · heat gain 25 W at 25 °C with 5 cm XPS

**Cost:** brief design ~USD 266–316 · current build **not costed**

**Bench (partner, 7–16 Dec, single runs):** sensors respond · 4 relays click · pump on separate supply, no 2 A fuse · AUTO on USB · DS18B20 differ up to ~3 °C

**Software (laptop only):** 12 firmware risks · model 85 tests, 99.8 % · patched 200 · log tool 102 (21 checks) · Wi-Fi mock 127 · integration 48 · detector 338 · PoC 22

| Mold test (public photos) | Result | Verdict |
|---|---|---|
| v2.2 check, HF | AUC 0.598 (0.477–0.693); no-mold 4/40, mold 6/74 | no discrimination |
| v2.2 synthetic | green 18/18, cobweb WATCH 22/25 | logic only |
| v3 CNN, D-ZEN | AUC 1.000, recall 1.000, FA 0.066 (0.033–0.115) | pass on point estimates |
| v3 CNN, D-MEND cross | AUC 0.625, recall 0.852, FA 0.820 | FAIL |
| v3 CNN, D-MEND seen | AUC 0.893, recall 0.711, FA 0.090 | FAIL |
| v3 CNN, M18K healthy | 95.6 % photos flagged | FAIL |
| Healthy-only, D-ZEN, all | AUC 0.999, recall 650/652, FA 6/167 | PASS |
| Healthy-only, D-ZEN, N = 20 | AUC 0.996, recall 0.986, FA 0.053 | enough here |
| Healthy-only, D-MEND | AUC 0.782, recall 24/128, FA 0.045 | FAIL |
| Healthy-only, M18K | 35/45 photos (78 %) alarmed | false alarms |
| Healthy-only, HF | AUC 0.35, recall 0/4 | inconclusive |

**Gates (cross-domain):** AUC ≥ 0.85 (lower ≥ 0.75) · recall ≥ 0.75 · FA ≤ 0.20 · **v3 overall: NOT PASSED**

**Never say:** validated · detects mold in our box · targets achieved · tested on hardware (for our software) · demo proves accuracy
