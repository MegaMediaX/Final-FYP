# Water level sensor: calibration result (18 Dec 2026)

Sensor: "Plastic Float Level Switch 150mm M10" (reed switch, ON/OFF, NOT resistive).
Datasheet: float_datasheet.pdf (on the PC in this folder). NC as shipped: closed with the
float DOWN, open with the float UP. Flip the float on the stem for NO. Max 0.5 A.

Wiring (sensor ESP32, NodeMCU-32S):
  3V3 -> float wire 1 ; float wire 2 -> SVP (GPIO36) ; GPIO36 -> 560 ohm -> GND
  Float wires soldered or screwed straight to the pins. NOT in breadboard holes:
  the breadboard joint was the cause of the 0 readings (tests 1-4).

Measured (test 5, direct wiring, 32-sample average, 12-bit, 11 dB):
  Float DOWN (switch closed): raw = 4095, about 3155 mV, steady
  Float UP   (switch open)  : raw = 0,    about 142 mV, steady
  Transitions clean, no in-between values, no bounce seen.
  Jumper 3V3 -> SVP: raw 4095 (board OK). Log: lvl_log_18dec.txt on the PC.

Numbers for the iot / main sketch:
  LVL_THRESHOLD_RAW = 2000      // raw >  2000 -> switch closed ; raw < 2000 -> open
  LVL_DEBOUNCE_READS = 3        // same state 3 reads in a row before it changes
  With the float as shipped (NC): closed = float DOWN = WATER LOW ; open = WATER OK
  CHOSEN 18 Dec (team): float flipped (NO, fail-safe): closed = WATER OK ; open = WATER LOW
    (a broken or unplugged wire reads as WATER LOW, not as OK). Re-test after flipping: pending.

Switching point: the switch does not change with the float resting on its bottom stop; the
float must rise about 3 mm above the stop (team observation, 18 Dec). Allow for it when mounting.

DONE 18 Dec in iot/blynk_sensor_board.ino (not compiled/uploaded yet): dropped LVL_EMPTY_RAW / LVL_FULL_RAW, the
percent maths and the OPEN/SHORT fault check (0 and 4095 are both normal for a switch);
replaced with threshold 2000 + 3-read debounce (0.5 s reads); V3 = 100 OK / 0 LOW.
Report: sensorcode/docs/water level report.docx/.pdf (scripts/water_level/water_level_report.py).
