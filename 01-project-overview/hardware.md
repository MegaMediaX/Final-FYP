# Hardware: build, pins, power (updated 19 Dec 2026, evening)

> **Relay map changed on 19 Dec (evening).** The pump and chamber fans swapped channels (pump now CH2, fans CH3), TEC A+B cooling moved to CH7 and the LED strips to CH5. The relay diagram was redrawn (Rev D, `06-deliverables/hardware-reports/relay schematic wiring diagram.png`). **The main control code still uses the old map** (see `software.md`): do not upload it until it is changed.

## Physical build
- **Chamber:** clear plastic storage box, 80 L (680 x 465 x 360 mm). **Bare box: no XPS foam fitted for now.** The thermal study says 5 cm XPS would be needed to hold 18-25 °C on a 35 °C day. Reports treat foam as "if added".
- **Base board:** wood, 76 cm long x 62 cm wide. It is covered in green carpet and stiffened underneath by a double-H frame. The chamber and the electric box are fixed on it, and the batteries sit beside the box.
- **Electric box:** holds the 12 V PSU (leave vent holes), 2 NodeMCU-32S, the buck converter, the breadboard and the relay board.
- **Chamber fans:** holes in the two wide walls, facing each other. **Wire nets** cover the intake and exhaust on the outside, against contamination.
- **Peltier kit:** fitted through the roof and sealed with silicone. It has 4 hot-side fans (do not mention any cold-side fan). Modules A+B are on CH7 (cooling). Modules C+D are on CH6 with **reversed polarity (heating)**. The **TS1 thermostat is not fitted** (the user decides later).
- **Water tank:**
  - 2 mm acrylic, 38 x 16 x 27.5 cm outside and 37.6 x 15.6 x 27.3 cm inside, joined with hot glue and silicone.
  - Designed for **15 L** (25.6 cm deep); full to the rim it holds 16.0 L.
  - Stress analysis: long wall 14.5 MPa, a safety factor of 4.8. The fill test held. Check the walls weekly.
- **Pump:** sits mid-way along the tank's wide side, facing the mushrooms. It feeds a capped tube drilled with small holes, which works as a sprinkler.
- **Sensor placement:**
  - Soil probes: 45 cm apart, about 11-12 cm from each short end, on the centre line.
  - DHT22: mid-height on a side wall.
  - CO2 sensor: same wall, below the DHT22, at least 10 cm lower and 5-10 cm above the bed.
  - Float: about 3 mm above its bottom stop.
- **Cameras:** one on each opposite wall, facing each other (short end walls). Not mounted yet.

## Sensor board (NodeMCU-32S)
| GPIO | Use |
|---|---|
| 27 | DHT22 data (VCC 3V3, module has its own pull-up) |
| 33 | DS18B20 bus, both probes. One 4.7 kΩ leg on 3V3, the other on GPIO33 |
| 34 / 35 | Soil probe 1 / 2 AO (resistive fork + LM393 modules) |
| 26 | Soil probes VCC, pulsed |
| 16 / 17 | MH-Z14A. Sensor TXD (green) → 16, RXD (blue) ← 17, red to 5 V buck, black to GND. Yellow PWM, white analog and brown HD are unused and taped |
| 36 (SVP) | Float. 3V3 → float → SVP, SVP → 560 Ω → GND |
| 18 | IN1 humidifier |
| 19 | IN2 pump (moved 19 Dec; IN2/IN3 assumed still on GPIO19/23, not confirmed) |
| 23 | IN3 chamber fans (moved 19 Dec) |
| 25 | IN4 cooler hot-side fans |
| 13 | IN7 TEC A+B (cooling) |
| 14 | IN6 TEC C+D (heating, reversed) |

Relay board: 8-channel SRD-05VDC opto, jumpers on HIGH (active high), 10 A per channel. CH8 is unused.

## Camera board (NodeMCU-32S)
| GPIO | Use |
|---|---|
| 16 / 17 | Camera 1. U0T → 16, U0R → 17 |
| 25 / 26 | Camera 2. U0T → 25, U0R → 26 |
| 21 / 22 | DS3231 SDA / SCL (VCC 3V3) |
| 27 | Relay IN5 (LED strips; wiring confirmed by the user, light seen working in photos 19 Dec) |

The cameras run on 5 V from the buck, each with 1 GND wire to the common ground.

## Relay wiring (19 Dec, Rev D)
- **12 V daisy chain:** 12 V into **COM5**, then linked COM5 → COM6 → COM7 → COM4 → COM3. All loads sit on **NO** (confirmed: the loads stop after the power-up blip, so they're not on NC). This chain is electrically parallel. The first link carries everything (about 15-17 A with both TEC halves), so it needs at least 2.5 mm² wire and a fuse on the feed. A separate thick feed to COM6/COM7 is recommended.
- **5 V group:** CH1 humidifier and CH2 pump. Never join it to the 12 V group (CH3-CH7).
- **Pump supply is unclear:** the 18 Dec decision moved the pump to 12 V, but the 19 Dec map and diagram put CH2 on 5 V. Check with a meter before the pump test.
- **Common GND:** supply V−, buck IN− and OUT−, both ESP32s, all sensors, the cameras, the relay board and the battery −. Heavy returns go to V− on thick wire.

| Relay | Load | Supply | Fuse | Protection |
|---|---|---|---|---|
| CH1 | Humidifier | 5 V | 2 A | 100 µF |
| CH2 | Pump | 5 V (see above) | 2 A | 1N4007, stripe to + |
| CH3 | Chamber fans x2 | 12 V | 2 A | 1N4007 per fan |
| CH4 | Cooler fans x4 | 12 V | 2 A | diode per fan |
| CH5 | LED strips x2 in parallel, series resistor each (about 22 Ω), from camera GPIO27 | 12 V | 1 A | |
| CH6 | TEC C+D, heating (NO6 → C/D black, C/D red → bus −) | 12 V | 10 A | short 2.5 mm² return |
| CH7 | TEC A+B, cooling | 12 V | 10 A | short 2.5 mm² return |
| CH8 | unused | | | |

## Power
- **Supply path:** 12 V 20 A PSU set to 13.6 V → 20 A fuse → Schottky diode → bus +.
- **Battery path:** the two 12 V 20 Ah batteries are **already in parallel** (one pack). Pack + → 30 A fuse → low-voltage cut-off (11.5 V, at least 30 A) → Schottky → bus +. Pack − → bus −. The charger (5 A) connects at the pack. Not wired yet.
- **Schottky diodes:** at least 30 A / 40 V (MBR3045PT or MBR4045PT). The outer legs are anodes, and the middle leg and tab are the cathode, facing the bus.
- Never connect battery + directly to PSU V+.
- **Buck:** set to 5.00 V with no load. It feeds the relay board, the CO2 sensor, the humidifier and the cameras.

**Fuses** (ATO blade fuses in rated holders). **None are fitted yet (19 Dec).**
- 30 A x1: battery pack
- 20 A x1: PSU
- 10 A x2: CH6, CH7
- 3 A x1: buck input
- 2 A x4: CH1-CH4
- 1 A x1: ESP32/relay 5 V
- 1 A x1: CO2
- 1 A x2: cameras
- 1 A x1: LED strips
- Spares: 2 x 10 A and 2 x 2 A

**Capacitors:**
- 1000 µF 35 V: buck in
- 1000 µF 16 V: buck out
- 470 µF 16 V: relay board
- 100 µF 16 V x4: CO2, 2 x ESP32, humidifier
- 2200 µF 25 V: cooler bus
- 100 nF x8: fans, pump, GPIO36
- 470 µF 10 V + 100 nF at each ESP32-CAM

A higher voltage rating is fine. On electrolytics, the stripe goes to GND.

## Heat limits (cooler report section 10)
- **Material limits:** XPS about 70 °C, PP box about 100 °C (it melts at about 160 °C), kit housing below 60 °C, mushrooms harmed above about 30 °C.
- **Heater power:** the heater half gives 110-140 W against a need of about 6-10 W. That's why the code caps it at 5 min on and 3 min rest, and cuts it above 27 °C.
- **Stuck heater, bare box:** air about 40-50 °C, plate 80-110 °C.
