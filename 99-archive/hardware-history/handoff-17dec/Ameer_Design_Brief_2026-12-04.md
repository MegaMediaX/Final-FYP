# Design brief (as pasted by Ameer, 4 Dec 2026)

=== THE PROJECT ===
A fully automated Agaricus bisporus (button mushroom) farm for a graded course project. Harvesting is manual; everything else is automated. Chamber, already owned and not in the budget: Dunya 80 L clear polypropylene box, 680 x 465 x 360 mm (80 L is the label's usable volume).

Constraints:
- Hard budget ceiling $400 (donated money). Marks depend partly on BUDGET EFFICIENCY and ENERGY efficiency. Every component needs a justification: why this one, why not the alternative.
- One full cycle (~17 days) must run autonomously using PRE-COLONIZED compost, then the farmer refills water.
- Urban Lebanon: unreliable electricity, limited internet. Semi off-grid, must work offline.
- No real-time response needed. Slow reactions are fine.
- My rule: accuracy per dollar. Pick the cheaper, less accurate sensor unless its error would flip a decision.
- Mold detection is required: camera image divided into grid cells, each subdivided, RGB color comparison. GRAYSCALE IS BANNED, RGB only. Not a trained CNN.
- I have an 11-phase design document (docx) that is partly outdated; corrections are listed below.

How to work with me: be concise and practical. Confirm your understanding before proposing solutions. Ask before generating diagrams or images. Read my questions carefully, because I push back when you don't. Mention only what is critical beyond what I ask.

=== ARCHITECTURE (decided) ===
- ESP32 DevKit = controller. It owns ALL sensors and ALL relays and keeps running if the laptop is off. Reason: if the vision side fails, heating, misting and ventilation continue, so I lose imaging, not the crop.
- ESP32-CAM = single top-view camera. It uploads JPEGs over a local WiFi network (no internet) to a laptop. Auto white balance and auto exposure must be disabled in the sensor registers, because they would normalize away the color changes being detected. It needs a USB programmer base and a clean 5 V supply with a 470 uF capacitor beside it. Mount it OUTSIDE the chamber, looking down through the clear lid, because the board is not rated for 90-95% RH. Lid condensation fogging is a risk to test first. A standard ~54 deg camera from ~130 mm above the casing covers only ~130 mm of a 680 mm bed, so I need a wide-angle (120 deg+) variant.
- Laptop = server: grid-based RGB comparison, growth-rate-per-cell over time, baseline reset at casing, logging.
- History: the design went ESP32-only -> Pi 4 + ESP32 -> the Raspberry Pi was DROPPED and replaced by the laptop. Raspberry Pi (all models), Arduino Nano/Uno and Pico W were evaluated and NOT chosen. The Pi cost $110 locally (a Zero 2 W was $95 against a ~$15 official price), and the SD-card failure mode was unwanted. The ESP32 stays for pin count, WiFi, one toolchain shared with the ESP32-CAM, and expansion room.

=== COMPONENTS (decided) with reasons ===
CONTROL
- ESP32 DevKit (~$18, Electroslab; confirm 38-pin vs 30-pin).
- ESP32-CAM + USB programmer base (~$9 + $3-4).
- DS3231 RTC (~$7): the ESP32 clock resets on every power cut. Without the RTC a cut on day 9 restarts the stage counter at day 0, the system reverts to case-run behaviour (24 C, no ventilation) and the crop is lost.
- 8-channel 5V optocoupler relay module, Electroslab C080 ($4). 10 A / 30 VDC per channel (rating is per channel, not per module). The "5 V" is only the COIL voltage; contacts switch 12 V or 5 V loads. All loads on NO contacts, so a dead controller means everything is off. With the ESP32: pull the JD-VCC jumper, 5 V on JD-VCC, ESP32 3.3 V on VCC, common ground. Bench-test the trigger level (listing says high, most such boards are low). Set every relay pin to "off" at the top of setup() and avoid boot-sensitive pins (GPIO 0, 2, 5, 12, 15). Flyback diode across the pump motor. Do not parallel two contacts. Rejected: 12 V-coil, solid-state and PNP-transistor-driven (RobotPiShop) modules.

SENSING (every sensor must drive an actuator; that is the design principle)
- SHT31 or DHT22 x2: air temp + RH. RH MUST read up to 95%; DHT11 caps at 80% and is unusable.
- MH-Z14A NDIR CO2, 0-5000 ppm (Katranji EKT_438454, ~$28-30): drives the fans. Must be NDIR. MQ-135 is not selective, drifts with humidity, needs a ~150 mA heater and burn-in; CCS811/ENS160 "eCO2" values are fake. Auto baseline calibration (ABC) must be switched OFF over UART at startup, otherwise it recalibrates against the sealed case run (5,000+ ppm for a week) and reads low. The listing mentions PWM/analog, so CONFIRM UART pins exist. Mount near the exhaust, away from mist (non-condensing sensor). The mycelium produces the CO2 itself; venting is the only control.
- DS18B20 waterproof probe in the casing: casing temperature lags air by hours and is what triggers pinning.
- 2 resistive soil moisture modules (Electroslab D059, $0.80 each): pulsed ~100 ms per minute (0.17% duty, ~600x less charge), so corrosion is not an issue over 17 days. Powered from a GPIO pin, read as a relative trend from a baseline set at casing, not absolute %. Two probes cross-check each other. Rejected: capacitive (4x the price), EC (salinity rises as water evaporates, so irrigation logic would read backwards).
- Float switch 25 cm vertical (Katranji EKT_426427, $9): low-water cutoff protecting the atomizer disc. Test NO vs NC in a glass of water before mounting.
- Override button (~$1): manual stage advance. The day counter is a guess; it is also the recovery path if the RTC dies.
- Sampling: once per minute is enough.

ACTUATION
- PTC heater 70 W 12 V with built-in fan (Katranji EKT_622995, $15, 6 A, out of stock at last check). PTC because its resistance climbs with temperature, so it physically cannot exceed its plateau even if a relay welds closed (3 unattended weeks in a PP box). Rejected: 100 W PTC ($30), 200 W PTC, nichrome (no ceiling), reptile mat, incandescent bulb. Reversing polarity does NOT turn a PTC into a cooler.
- 2 x 80 mm 12 V fans (Electroslab, $3 each): ventilation, i.e. exchanging outside air for CO2 control. They are ~20x oversized for the need (~2-3 m3/h vs ~63 m3/h), which is correct: airflow is controlled by DUTY CYCLE (e.g. 30 s every 10 min), NOT PWM (5% duty is below the stall floor). Smaller fans give higher exit velocity, which dries the casing.
- DC5V ultrasonic atomizer/spray module x2 (RobotPiShop, incl. spare, $2.50 each): humidity 85-95% RH, 1-2 L of the water budget.
- DC motor water pump, 1 m head (RobotPiShop, $4.99) + 1 m tubing: wets the casing in short 30-60 s pulses, 3-5 L over the run. NOT the $2.99 mini pump (only 40-110 mm lift, need ~300-400 mm) and NOT the R385 diaphragm pump (not submersible, rusts).
- 3 x LED strip 12 V IP44 60 cm (Katranji EKT_382700, $1 each) + diffuser sheet: imaging light only (Agaricus needs no light). Diffuser is essential; bare 3014 chips make specular hot spots read as false-positive cells. Black out the clear box from OUTSIDE with MATTE material so ambient light does not shift every color value.

POWER
- Mains -> SMPS 12 V 20 A (Katranji EKT_220060, $12) -> 12 V rail -> loads. Mains -> smart lead-acid charger -> 12 V 7 Ah battery (Katranji EKT_8579, $10; 9 Ah at $13 is also possible) -> Schottky diode 10 A -> 12 V rail. The Schottky is REQUIRED (stops charger/SMPS back-feeding). 10 A inline fuse REQUIRED (a 20 A supply into a short in a plastic box is a fire), plus an 8 A fuse on the heater line. Battery = 84 Wh, about 5 h at the ~15 W no-heat load.
- XL4016 buck 12 V -> 5 V (RobotPiShop, $5): 5 V rail feeds relay coils, ESP32-CAM, atomizer, CO2 sensor. Headroom is unverified (~2 A load vs 9 A rating). 1000 uF capacitor on the rail.
- Charger: RobotPiShop 12 V 1.25 A ($4.99) or Katranji EKT_556001 12 V 2 A ($6, alligator clips: crimp ring terminals instead).

WATER SYSTEM (decided)
10 L reservoir partitioned INSIDE the chamber at the heater end by a separator panel 465 x 360 mm (full width and height), ~76 mm from the end wall (72 mm bay + panel thickness), filled to ~300 mm (= 10.0 L). Costs ~10.6% of the bed (0.316 -> 0.283 m2). The atomizer disc sits in this bay (2-5 cm of water above it), so there is no separate tank. Panel: 5 mm acrylic or rigid PVC (6-8 mm if only polypropylene); ~21 kg of force at 300 mm of water; cut to the actual INSIDE dimensions measured at bottom and top (the box tapers). PP does not bond with silicone: use a foam/rubber gasket in guide strips, PP-compatible adhesive, or plastic welding. Holes: mist outlet in the panel at 330-350 mm height, capped fill port in the lid above the bay, M10 float switch and pump tubing through the lid, foam gasket on the panel's top edge. Test with 10 L for 24 h on paper towels before any electronics go in.

INSULATION
10 mm foam over the box (~$6): bare 3 mm plastic loses ~75 W at 10 C delta, 10 mm foam ~22 W (my estimate). This lets the 70 W heater run at ~30% duty. It saves more energy per dollar than anything else in the build.

=== REJECTED (do not suggest again, reasons matter for my writeup) ===
- pH probe ($18): pH is set once by lime at casing prep and buffered (drift ~0.2-0.3 over 17 days); it cannot be corrected mid-run; glass probes need slurry contact and recalibration every few weeks. Use paper strips at prep ($2).
- NPK sensor ($45-80): an EC proxy calibrated for mineral soil, invalid on high-organic/saline compost, and non-actionable because nutrition is front-loaded.
- Any nutrient dosing: C:N 16-20:1 is fixed in the compost before delivery; the casing (peat + lime) is deliberately non-nutritive, since nutrients would feed Trichoderma and bacteria. Plain tap water only.
- O2 sensor (O2 barely moves at atmospheric pressure; CO2 is the signal), MQ gas sensors, DHT11, capacitive soil sensors, PWM fan control, a second camera, an extra float valve / second pump / second float switch.
- Peltier cooling (TEC1-12705 and the 240 W 4-fan plate): no thermal ceiling, needs a heatsink and fan, COP 0.3-0.5, and a dew-point problem (at 17 C / 90% RH the dew point is 15.3 C, so over half the cooling capacity condenses water the atomizer must replace). A used mini-fridge ($30-60, COP 1.5-2.5) is the better answer if cooling is ever unavoidable.
- Solar controller CTK3A (3 A, overloads on a 5.35 A panel).

=== GROWTH TARGETS ===
Case run d0-7: 24-25 C air and casing, RH 90-95%, CO2 HIGH is wanted (5,000-15,000 ppm), fans OFF.
Pinning d7-10: drop to 16-18 C (the temperature drop IS the pinning trigger; holding 24 C past day 7 gives a colonized bed with no mushrooms), CO2 below 1,000 ppm, fans on continuously.
Fruiting d10-17: 16-22 C, RH 85-92%, CO2 800-1,500 ppm, fans intermittent.
RH below 85% aborts pins; above 95% causes condensation and bacterial blotch. After pins form (~d10), water the casing, NEVER the pins. Casing pH 7.0-7.5. Stage switching: RTC day counter + override button. Expected first flush ~1.5-2.5 kg.
Humidity cannot replace watering: a saturated 80 L chamber holds only ~0.0015 L of vapour while the casing needs 3-5 L. Total water 5-7 L over the run.

=== CORRECTIONS TO MY OWN 11-PHASE DESIGN DOC ===
- Phase 5 needs TWO threshold sets (case run vs fruiting). As written it would vent at 1000 ppm through the case run and fight colonization.
- Phase 6 disease response is backwards: for cobweb (Cladobotryum), more airflow spreads it. The correct response is LESS airflow.
- Camera baseline must reset at casing (surface goes from brown compost to pale peat).
- Pre-colonized compost removes the easiest detection case (green Trichoderma on brown compost). Growth-rate-per-grid-cell over time is the primary method, because white cobweb vs white mycelium is not separable by color alone.
- Remove NPK, pH, O2 sensors, the nutrient/pH dosing logic and the pH/NPK sampling rows. The three budget tiers are no longer needed; one budget, low tier.

=== CURRENT BUDGET STATE ===
Electronics ~$168 (+ ~$8 VAT on Katranji lines; Katranji prices are +VAT). Substrate/consumables ~$90 are still physically required and not counted: compost ~$45, casing ~$15, foam ~$6, blackout ~$4, partition sheet ~$5, enclosure/glands/wire ~$15. I must ask my supervisor whether consumables count inside the $400. Estimated total ~$266-316 depending on that and on the optional items below.

=== UNDER DISCUSSION RIGHT NOW ===
1. A 240 W "semiconductor refrigeration plate, 4 fan" module ($69, SKU POW-ACC-061, supplier unknown). I asked to replace the separate fans, heat sinks and cooling parts with it. The previous chat's view: very inefficient (~20 A = my whole supply, battery lasts ~20 min, it would force a ~25 A fuse and a 30 A relay or MOSFET module plus a lockout so it never runs with the heater), and it does NOT replace the 80 mm ventilation fans, since it only recirculates inside air. Pending question to me: keep the two 80 mm fans and swap out only the Peltier chip and heat sink? Whether cooling is needed at all depends on my deadline (below).
2. Optional solar backup: 100 W panel (Katranji EKT_250880, $30) + 10 A PWM controller (EKT_338284, $22), ~$58 with VAT. It would cover about a quarter to a third of daily energy, outdoors only. Verdict so far: skip unless my supervisor weights renewable energy; check the controller has a lead-acid mode.

=== OPEN ITEMS ===
1. My project deadline (never given). Today is 4 Dec 2026, so passive pinning at 16-18 C is easier now, which probably removes the need for active cooling, but heating and insulation matter more for the 24 C case run. This decides item 1 above.
2. Pre-colonized compost supplier in Lebanon (perishable, longest lead time, phone calls only).
3. Supplier stock/prices: a combined parts inquiry is being sent to Electroslab, Katranji and RobotPiShop. The BOM must be rebuilt from their replies.
4. Wide-angle ESP32-CAM and lid-condensation fogging.
5. Laptop power (~15-30 W vs ~15 W for the whole rest of the system) and how it survives a power cut (laptop battery or its own hotspot hosting the WiFi), or state it as external infrastructure.
6. Status output if the laptop dies (OLED ~$3 or an ESP32-hosted page).
7. Verify 5 V rail headroom.
8. NOT YET DESIGNED, in this priority: grid detection algorithm (cell size, subdivision, flag thresholds, temporal growth-rate comparison, laptop software), GPIO pin allocation (ask before any diagram), two-mode threshold control logic, fail-safes for sensor failure, calibration and per-subsystem test checklist.
9. An earlier HTML BOM artifact and an XLSX BOM exist but are OUT OF DATE (they still contain the Raspberry Pi and two webcams). They need rebuilding from the current parts.
