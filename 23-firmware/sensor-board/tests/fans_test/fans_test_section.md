# Intake and Exhaust Fans – Test Results (17 Dec 2026)

## Test setup
- Controller: NodeMCU-32S running `automatic_control_code` (no new upload), USB serial COM5, 115200 baud.
- Actuator: intake and exhaust fans in parallel on relay CH2 (GPIO19, active high), 12 V supply.
- Method: serial commands from `fans_manual_test_1min.ps1`: read 10 s, F0, F1 for 60 s, F0. The script always sends `F0` before closing the port.
- Sensor feedback: `ALL` and `CTRL` lines every 5 s.
- Protection: none fitted yet (fuses and capacitors are still to come), so the run was kept short and attended.

## Switching
| Step | Command | Board reply | CTRL state |
|---|---|---|---|
| Baseline | – | – | mode=MANUAL, all relays 0 |
| 1 | F0 | MODE,MANUAL,cmd=F0 | fan=0 |
| 2 | F1 | MODE,MANUAL,cmd=F1 | fan=1 on all 12 lines; hum, cool, cfan, tec1, tec2 and pump stayed 0 |
| 3 | F0 | MODE,MANUAL,cmd=F0 | fan=0 |

No other relay changed and the board did not reset.

## Effect on CO2 (1 min run, 18:28:50 – 18:29:50)
| Time | CO2 (ppm) | RH (%) | air T (°C) | fan |
|---|---|---|---|---|
| 18:28:37 | 911 | 43.1 | 18.8 | 0 |
| 18:28:42 | 911 | 43.0 | 18.8 | 0 |
| 18:28:47 | 904 | 42.9 | 18.8 | 0 |
| 18:28:52 | 880 | 42.8 | 18.8 | 1 |
| 18:28:57 | 863 | 42.8 | 18.8 | 1 |
| 18:29:02 | 853 | 42.7 | 18.8 | 1 |
| 18:29:07 | 841 | 42.7 | 18.8 | 1 |
| 18:29:12 | 832 | 42.6 | 18.8 | 1 |
| 18:29:17 | 828 | 42.6 | 18.8 | 1 |
| 18:29:22 | 823 | 42.7 | 18.8 | 1 |
| 18:29:27 | 814 | 42.8 | 18.8 | 1 |
| 18:29:32 | 813 | 42.8 | 18.8 | 1 |
| 18:29:37 | 810 | 42.8 | 18.8 | 1 |
| 18:29:42 | 802 | 42.8 | 18.8 | 1 |
| 18:29:47 | 797 | 42.7 | 18.8 | 1 |
| 18:29:52 | 796 | 42.8 | 18.8 | 0 |

With the fans off, CO2 was almost flat (911 → 904 ppm). During the 60 s run it fell from 904 to 797 ppm (−107 ppm, about −12 %). The fastest drop was in the first 15 s, as fresh air replaced the box air. RH and temperature did not change significantly.

## Result
PASS: CH2 switches both fans on command and the air exchange measurably lowers CO2.
Still to confirm by eye: both fans spin, and the intake blows in while the exhaust blows out.

Raw log: `fans_manual_test_1min_2026-12-17_serial_log.txt`.
