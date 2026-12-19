# Humidifier – Test Results (17 Dec 2026)

## Test setup
- Controller: NodeMCU-32S running `automatic_control_code` (no new upload), USB serial COM5, 115200 baud.
- Actuator: humidifier on relay CH1 (GPIO18, active high).
- Method: commands sent over serial by a PowerShell script (`humidifier_manual_test*.ps1`). Each serial command puts the board in MANUAL mode. The script always sends `H0` before closing the port.
- Sensor feedback: the board prints an `ALL` line (sensor readings) and a `CTRL` line (relay states) every 5 s.
- Protection: none fitted yet (fuses and capacitors are still to come), so the runs were kept short and attended.

## Test 1 – 10 s switching test (humidifier in the box)
| Step | Command | Board reply | CTRL state |
|---|---|---|---|
| Baseline | – | – | mode=AUTO, hum=1 (RH 50.4 % < 85 % target) |
| 1 | H0 | MODE,MANUAL,cmd=H0 | hum=0, all others 0 |
| 2 | H1 | MODE,MANUAL,cmd=H1 | hum=1, all others 0 (2 lines) |
| 3 | H0 | MODE,MANUAL,cmd=H0 | hum=0, all others 0 |

Each command was answered within about 10 ms. No other relay changed, and the board did not reset.
The baseline also shows that AUTO mode turns the humidifier on when RH is below the target.

## Test 2 – 1 min run (humidifier outside the box)
H1 from 17:25:54 to 17:26:54, then H0. All 12 CTRL lines during the run showed hum=1 with all other channels at 0. After H0, hum=0.

| Time | RH (%) | hum |
|---|---|---|
| 17:25:42 | 49.7 | 0 |
| 17:25:47 | 49.6 | 0 |
| 17:25:52 | 49.6 | 0 |
| 17:25:57 | 49.5 | 1 |
| 17:26:02 | 49.5 | 1 |
| 17:26:07 | 49.4 | 1 |
| 17:26:12 | 49.2 | 1 |
| 17:26:17 | 49.0 | 1 |
| 17:26:22 | 48.9 | 1 |
| 17:26:27 | 48.7 | 1 |
| 17:26:32 | 48.5 | 1 |
| 17:26:37 | 48.4 | 1 |
| 17:26:42 | 48.2 | 1 |
| 17:26:47 | 48.5 | 1 |
| 17:26:52 | 48.7 | 1 |
| 17:26:57 | 48.9 | 0 |

The humidifier was outside the box and the sensor was inside, so RH was not expected to rise. This run checks the relay switching and the stability of the 1-minute on-time. The slow drift follows the room air.

## Result
PASS for relay control: CH1 switches the humidifier on and off on command, with no effect on the other channels and no resets.
Still open: a closed-box run (about 2 min) to measure the RH rise for the performance graph.

Raw logs: `humidifier_manual_test_2026-12-17_serial_log.txt`, `humidifier_manual_test_1min_2026-12-17_serial_log.txt`.
