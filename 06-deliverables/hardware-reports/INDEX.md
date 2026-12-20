# Hardware part reports (Ameer), state 19 December 2026

One final report per part, as `.docx` and `.pdf`. Each covers how the part works and how the ESP32 reads or switches it, a wiring diagram, the code, Serial Monitor output and tests, and the problems faced. Diagrams, graphs and photos used in the reports sit next to them (`.pdf` + `.png` / `.jpg`).

| Report | Part | Last updated |
|---|---|---|
| `humidity sensor report` | DHT22 air temperature and RH (GPIO27) | 18 Dec |
| `temperature report` | DS18B20 x2 (GPIO33) | 18 Dec |
| `soil moisture sensor report` | 2 soil probes (GPIO34/35, VCC pulsed on GPIO26) | 18 Dec |
| `co2 sensor report` | MH-Z14A (UART 16/17) | 18 Dec |
| `relay report` | 8-channel relay board | 19 Dec |
| `pump report` | Pump (now CH2; report says CH3) | 19 Dec |
| `cooling system thermal study report` | Cooling load and capacity study | 19 Dec |
| `cooler report` | Peltier cooler (CH7 cool, CH6 heat) and 4 hot-side fans (CH4) | 19 Dec |
| `fans report` | Chamber intake and exhaust fans (now CH3; report says CH2) | 19 Dec |
| `humidifier report` | Humidifier (CH1) | 19 Dec |
| `water level report` | Float switch (GPIO36) | 19 Dec |
| `water tank report` | 15 L acrylic tank | 19 Dec |
| `physical design report` | Box, base, electric box, general build facts | 19 Dec |
| `camera report` | Camera board, 2 x ESP32-CAM, DS3231, LED light (CH5) | 19 Dec |

Not written yet: IoT report, battery and power report, whole-project report.
Due: the relay-looping fix of 19 Dec (missing ESP32 GND) still has to go into the relay report's "problems faced" section.

- `datasheets/`: NodeMCU-32S, ESP32-CAM, DS3231, S-100-5 power supply, float switch.
- `scripts/`: the Python builders for each report, schematic and graph (python-docx, reportlab, Pillow).

## Known stale or wrong (checked 19 December 2026; report contents not edited)

Current relay map: CH1 humidifier (GPIO18), CH2 pump 5 V (GPIO19), CH3 chamber fans 12 V (GPIO23), CH4 cooler hot-side fans (GPIO25), CH5 LED strips (camera board GPIO27), CH6 TEC C+D heating, reversed (GPIO14), CH7 TEC A+B cooling (GPIO13), CH8 unused. That IN2/IN3 stayed on GPIO19/23 and only the loads moved is assumed, not confirmed.

All reports: no fuses, watchdog or thermal cut-out are fitted, whatever a report or diagram shows. The main control code still uses the old CH2/CH3 map.

| Report or file | Stale or wrong |
|---|---|
| `relay report` | Docx and PDF (both re-copied 19 Dec evening) match: Rev C text, CH5-CH7 updated, but still the old CH2 fans / CH3 pump, and the 12 V COM group given as CH2-CH7 (now CH3-CH7, with CH1-CH2 on 5 V). Figure 2 inside the report is the Rev C diagram; the separate diagram files here are Rev D (current). Its test procedure says to upload `automatic_control_code` (old map): do not follow it. Missing-GND looping fix not included. |
| `pump report`, `pump schematic wiring diagram` | Show CH3, GPIO23 and a 12 V feed; the pump is now on CH2 at 5 V. Shows a fuse that is not fitted. No water-low interlock or daily cap exists. |
| `fans report`, fans diagram and graphs | Show CH2, GPIO19; the fans are now on CH3. Mentions "CH4-CH6" cooler code and TEC on CH5/CH6. |
| `cooler report`, cooler diagram | Says fuses are being fitted; none are. The diagram draws F1-F6 as if present. |
| `camera report`, camera diagram | Diagram note still says pump on CH3 and draws fuses that are not fitted. |
| `cooling system thermal study report` | Recommends a cold-side fan (project rule: do not mention it in reports). Shows TEC halves on CH5/CH6; now CH7/CH6. A bare box likely cannot hold 18 C in a warm room. |
| `water tank report` | Says the pump is on CH3, GPIO23; now CH2. |
| `humidifier report` | CH1 is current. Refers to the older "CH4-CH6" cooler code. |
| `co2 sensor report` | Refers to a 1 A fuse that is not fitted. |
| `automatic control schematic wiring diagram` | Dated 11 December; predates the current map. |
| `sensor_wiring_schematic` | Dated 7 December; early drawing, not checked against the current wiring. |
| Report builders in `scripts/` | The camera and cooler builders are older than their reports and still use the old map (cooler CH5/CH6, camera light CH7); running them would overwrite the newer files. No builder for the relay report is here; `scripts/relay/relay_sch.py` draws the diagram only (not run here). |
