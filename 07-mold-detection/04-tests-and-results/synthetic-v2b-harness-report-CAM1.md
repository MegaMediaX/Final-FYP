# Synthetic v2 evaluation

Engine `molddet2`; generated 2026-12-17 by `03-code/evaluate2.py`. Config `configs/tuned-cam1.yaml`, SHA-256 `bd4647bb71204afdbd8131e875151a5ab9cef037b26cc97f4a1bff6e1f5d2a0d`. Delay is measured from the first frame whose true mold area reaches A_min = 600 mm2.

**Rung 1 evidence only (design-v2 8.1):** synthetic data verifies logic; it says nothing about real mold, real fog or real false-alarm rates. Cameras are not pooled: CAM1 is the tuning stream, CAM2 the test stream, and CAM2 results are only meaningful if the config was frozen (hash above) before CAM2 was looked at.

## CAM1 (tune)

### False alarms on the no-mold run

| no-mold runs | camera-weeks | false-alarm episodes | per week | two-sided 95 % CI | one-sided 95 % upper bound |
|---|---|---|---|---|---|
| 4 | 9.71 | 0 | 0.00 | [0.00, 0.38] | 0.31 |

Episodes are runs of identical ALARM_* status; an alarm latch hides later false alarms until `ack`, so the count is a lower count if the latch is never cleared.

### Per-event detection

Overall 9/12 events detected (rate 0.75, 95 % CI [0.43, 0.95], lower bound 0.47); 0 events never reached A_min and are excluded. Events within a group are start positions (centre / edge / corner), not independent replicates of the world: the intervals are exact for the binomial model but optimistic about generalisation.

| substrate @ speed mm/day | detected | rate | 95 % CI (exact) | 95 % lower bound | delay h median (min-max) |
|---|---|---|---|---|---|
| cobweb @ 10 | 0/2 | 0.00 | [0.00, 0.84] | 0.00 | n/a |
| cobweb @ 3 | 1/2 | 0.50 | [0.01, 0.99] | 0.03 | 95 (95-95, n=1) |
| green_mycelium @ 10 | 2/2 | 1.00 | [0.16, 1.00] | 0.22 | 21 (19-23, n=2) |
| green_mycelium @ 3 | 2/2 | 1.00 | [0.16, 1.00] | 0.22 | 12 (-1-25, n=2) |
| green_peat @ 10 | 2/2 | 1.00 | [0.16, 1.00] | 0.22 | 19 (19-19, n=2) |
| green_peat @ 3 | 2/2 | 1.00 | [0.16, 1.00] | 0.22 | 14 (4-25, n=2) |

| speed mm/day | detected | rate | 95 % CI (exact) | 95 % lower bound | delay h median (min-max) |
|---|---|---|---|---|---|
| 3 | 5/6 | 0.83 | [0.36, 1.00] | 0.42 | 25 (-1-95, n=5) |
| 10 | 4/6 | 0.67 | [0.22, 0.96] | 0.27 | 19 (19-23, n=4) |

| start position | detected | rate | 95 % CI (exact) | 95 % lower bound | delay h median (min-max) |
|---|---|---|---|---|---|
| centre | 5/6 | 0.83 | [0.36, 1.00] | 0.42 | 19 (-1-95, n=5) |
| edge | 4/6 | 0.67 | [0.22, 0.96] | 0.27 | 22 (19-25, n=4) |

Spread of detection delay over start positions (max - min, hours; small = grid-position independent):

- green_mycelium @ 10: 4 h
- green_mycelium @ 3: 26 h
- green_peat @ 10: 0 h
- green_peat @ 3: 21 h
