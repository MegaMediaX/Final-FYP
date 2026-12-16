# Project overview
Source: handoff/status/plan/hardware/software .md + helper reports in 05-research-findings/.

**What:** Automated *Agaricus bisporus* (button mushroom) farm in an 80 L clear PP box, budget cap $400.
**Targets:** 18-25 C, 85-90 % RH, CO2 < 1000 ppm. Runs offline, reports to the farmer over Wi-Fi.
**Architecture (settled by the 10-16 Dec files):** two ESP32 boards.
- Sensor board (NodeMCU-32S): 2x DS18B20, DHT22, 2 soil probes, MH-Z14A CO2, 8-ch relay board (4 used: humidifier, fans, pump, cooler), Wi-Fi.
- Camera board (NodeMCU-32S): 2x ESP32-CAM + DS3231; laptop does mold detection (RGB grid cells). Camera board is OFF in the current build.
- Cooler: 4 Peltier modules (TEC1-12705) on a cold plate, needs cold-side 12 V fan + 5 cm XPS.
**Rules from owner Ameer:** keep 18-25 C; do not compile/upload/touch any Arduino board unless Ameer asks; one hardware step at a time (test, confirm, move on); fuses, flyback diodes, level shifters; each tested part gets a package (code, schematic, report PDF+DOCX, photos, graphs).
**Caveat:** the 4 Dec brief decided a different design (1 ESP32 + 1 Wi-Fi camera, PTC heater, no Peltier, laptop server). No file records the switch. See 05-research-findings/02-documents-analysis.md.
