# Hardware: boards, pins, relays, fuses and power

Last updated: 17 Dec 2026. Where the 4 Dec pin record and later tested work differ, the later tested work is used here, and the differences are listed at the end.

## Boards

| Board | Parts | Role |
|---|---|---|
| Sensor ESP32 (NodeMCU-32S) | DHT22, 2 DS18B20, 2 soil probes, MH-Z14A, 8-channel relay board (6 used), pump, fans, humidifier, cooler | Sensing, control, Wi-Fi |
| Camera ESP32 (NodeMCU-32S) | 2 ESP32-CAM (AI-Thinker), DS3231 RTC | Scheduled photo pairs for mushroom status. Cameras on opposite end walls (changed 17 Dec). Left unpowered in the current build. |

## Sensor board pins

| GPIO | Used for | Note |
|---|---|---|
| 27 | DHT22 data | Air temperature and RH |
| 33 | DS18B20 bus, both probes | One 4.7 kΩ pull-up to 3V3 |
| 34 | Soil probe 1 AO | |
| 35 | Soil probe 2 AO | |
| 26 | Soil probe VCC, pulsed | Power only during read |
| 16 | MH-Z14A RX (UART) | ABC off |
| 17 | MH-Z14A TX (UART) | |
| 18 | Relay CH1, humidifier | Active high |
| 19 | Relay CH2, chamber fans | Active high |
| 23 | Relay CH3, pump | Active high |
| 25 | Relay CH4, cooler hot-side fans | Active high |
| 13 | Relay CH5, TEC half 1 (modules A+B) | Active high |
| 14 | Relay CH6, TEC half 2 (modules C+D) | Active high |
| 36 | Float switch (planned, paused) | Divider with 470 Ω, threshold about ADC 850 |

Relay board: 8-channel SRD-05VDC opto board, trigger jumpers set to HIGH, no JD-VCC jumper. Each channel is rated 10 A, which is why the cooler is split across CH5 and CH6. CH7 and CH8 are unused.

## Camera board pins

| GPIO | Used for |
|---|---|
| 16 | Receives Camera 1 TX |
| 17 | Sends to Camera 1 RX |
| 25 | Receives Camera 2 TX |
| 26 | Sends to Camera 2 RX |
| 21 | DS3231 SDA |
| 22 | DS3231 SCL |

Camera ESP32-CAM boards: 5 V from the supply, common ground with the camera board. IO0 and EN are not tied low in normal running. They are tied low only to flash.

Camera placement (17 Dec): Camera 1 and Camera 2 on opposite walls, facing each other, outside the chamber air in light-tight housings with a matte black foam ring against the wall. Walls: the two short end walls (465 mm), 680 mm apart, unless the water bay is kept at one end, in which case the two long walls. Keep clear of the two fan openings. Lens hole through the XPS at each camera. A white card fixed inside the box in each camera's view. Camera firmware v2 locks white balance and exposure (design brief).

Camera safety parts (proposed 17 Dec): 1 A fuse on each camera's 5 V wire (changed 17 Dec: cameras now take 5 V from the shared 12 V to 5 V buck, not the S-100-5; the camera ESP32 stays on laptop USB, VIN not connected, buck GND common); 470 uF 10 V electrolytic plus 100 nF ceramic at each ESP32-CAM 5V/GND pin (brown-out during capture); link wires as twisted pairs with ground, 1.5 m at most. No level shifter: both sides are 3.3 V logic. Flash LED (GPIO4) not used.

## Loads

| Relay | Load | Supply | Fuse | Diode |
|---|---|---|---|---|
| CH1 | Humidifier (USB float type, starts misting when powered) | 5 V from buck | 2 A | Confirm with the device |
| CH2 | Chamber fans, intake and exhaust (both) | 12 V | 2 A | Fit 1N4007 across each fan (planned) |
| CH3 | Pump (SHX-150 type, 60-300 cm head) | 5 V from buck | 2 A | 1N4007 across pump, stripe on the + (red) side. Tested. |
| CH4 | Cooler hot-side fans (4 x 80 mm) | 12 V | 2 A | Fit across each fan (planned) |
| CH5 | TEC half 1, modules A+B | 12 V battery and supply | 10 A | Confirm with the TEC wiring |
| CH6 | TEC half 2, modules C+D | 12 V battery and supply | 10 A | Confirm with the TEC wiring |

## Fuses (12 V and 5 V sides), 12 in total

Car blade (ATO/ATC) fuses with inline holders. Holders for 20 A and 30 A must be rated for that current, not the thin cheap type. Buy 2 spares each of 10 A and 2 A.

| Where | Fuse | Qty |
|---|---|---|
| Each battery +, before its diode | 30 A | 2 |
| 12 V supply +, before its diode | 20 A | 1 |
| TEC half 1 (CH5 COM) | 10 A | 1 |
| TEC half 2 (CH6 COM) | 10 A | 1 |
| Buck converter 12 V input | 3 A | 1 |
| Cooler hot-side fans (CH4) | 2 A | 1 |
| Chamber fans (CH2) | 2 A | 1 |
| Humidifier (CH1) | 2 A | 1 |
| Pump (CH3) | 2 A | 1 |
| ESP32 and relay board feed (5 V side) | 1 A, or a resettable PTC | 1 |
| MH-Z14A CO2 sensor | 1 A | 1 |

Rule: a fuse always goes on the + wire, as close to the source as possible, and its rating must be below the wire's rating. The picture `fuse guide.png` in `sensorcode/docs/` shows the fitting.

## Capacitors

| Where | Value | Qty |
|---|---|---|
| Buck input (12 V) | 1000 µF, 35 V, low-ESR electrolytic | 1 |
| Buck output (5 V rail) | 1000 µF, 16 V, low-ESR | 1 |
| Relay board DC+ / DC- | 470 µF, 16 V | 1 |
| MH-Z14A | 100 µF, 16 V | 1 |
| Each ESP32 (VIN to GND) | 100 µF, 16 V | 2 |
| 12 V bus at the cooler | 2200 µF, 25 V | 1 |
| Across each fan and the pump (noise) | 100 nF ceramic, 50 V | 7 |

## Power

- Main: 12 V, 20 A supply from mains. Set to about 13.5-13.8 V so it carries the load before the batteries.
- Backup: two 12 V, 20 Ah batteries, each through a 30 A Schottky diode, cathodes joined to the 12 V bus. Each battery + has its own 30 A fuse before the diode.
- Low-voltage cut-off, 12 V, cuts near 11.5 V, rated 30 A.
- Charger: PWM from mains. The existing SUN CHONGLIC FON-1205B is only 5 A, so batteries alone can only carry the cooler in cool weather at low duty.
- Buck converter 12 V to 5 V feeds the breadboard + and - strips, the relay board coil supply, the pump and the humidifier. Set to 5.00 V with no load. First board faulty, replaced 16 Dec.
- Sensor ESP32 is on USB during testing. Never connect USB and VIN together.
- Keep the 3.3 V and 5 V rails separate. Do not join two regulator outputs.
- Cooler wiring: battery + and the supply + go through CH5 and CH6 COM. The TEC negatives go straight to the battery - with a short, thick wire. The hot-side fans take their own 12 V.
- Wire: 2.5 mm² for relay and TEC returns, 4 mm² for battery and bus lines. Screw terminals only at the joints.
- 12 V supply label photo is pending. Its rating sets the final fuse and wire sizes.

## Parts list (working)

- 2 NodeMCU-32S (sensor and camera board)
- 2 ESP32-CAM
- DS3231 RTC
- DHT22 (air temperature and RH)
- 2 DS18B20, waterproof
- 2 capacitive soil probes with interface boards
- MH-Z14A CO2 sensor
- 8-channel relay board (SRD-05VDC opto, 10 A per channel)
- 5 V buck converter (replacement)
- Pump (SHX-150 type, 60-300 cm head)
- Humidifier (USB float type with centre button)
- Peltier cooler kit: 4 x TEC1-12705 on a cold plate with fins, 2 hot sinks, 4 fans. Needs an added 12 V fan on the cold side.
- 2 chamber fans, 12 V
- 2 x 12 V, 20 Ah batteries, 2 x 30 A Schottky diodes, low-voltage cut-off, PWM charger
- Clear PP box, 80 L (680 x 465 x 360 mm)
- XPS insulation, 5 cm outside the box for the cooler case

## Differences from the 4 Dec pin record

| Item | 4 Dec record | Current, tested |
|---|---|---|
| Air sensor | 2 DHT11 (P27, P32) | 1 DHT22 on GPIO27. DHT11 is capped at 80 % RH. |
| Soil | 1 probe on P34 | 2 probes on P34 and P35, power pulsed on P26 |
| CO2 | PWM on P36 | UART on P16/P17, ABC off |
| Relays | No GPIO assigned | Assigned as in the table above. Cooler split across CH5/CH6. |
| Pump | SHX-150, no pin | Pump on CH3 (GPIO23) |
| Camera link | Wired UART, P16/P17 and P25/P26 | Same. Camera board is OFF in the current build. |
