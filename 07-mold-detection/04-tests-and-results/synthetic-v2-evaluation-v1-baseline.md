> SUPERSEDED (review fix L6): v1 `molddet` baseline kept only as the comparison row (3.7 false alarms per week). Not the current detector. Synthetic data.

# Synthetic v2 evaluation

Engine `molddet`; generated 2026-12-17 by `03-code/evaluate2.py`. Config `configs/synthetic.yaml`, SHA-256 `3f2814859c099a9660361b9187740eba02064e72c3173e4ffcc7a9a587d17172`. Delay is measured from the first frame whose true mold area reaches A_min = 600 mm2.

**Rung 1 evidence only (design-v2 8.1):** synthetic data verifies logic; it says nothing about real mold, real fog or real false-alarm rates. Cameras are not pooled: CAM1 is the tuning stream, CAM2 the test stream, and CAM2 results are only meaningful if the config was frozen (hash above) before CAM2 was looked at.

## CAM1 (tune)

### False alarms on the no-mold run

| no-mold runs | camera-weeks | false-alarm episodes | per week | two-sided 95 % CI | one-sided 95 % upper bound |
|---|---|---|---|---|---|
| 1 | 2.43 | 9 | 3.71 | [1.69, 7.03] | 6.47 |

Episodes are runs of identical ALARM_* status; an alarm latch hides later false alarms until `ack`, so the count is a lower count if the latch is never cleared.

### Per-event detection

Overall 16/36 events detected (rate 0.44, 95 % CI [0.28, 0.62], lower bound 0.30); 0 events never reached A_min and are excluded. Events within a group are start positions (centre / edge / corner), not independent replicates of the world: the intervals are exact for the binomial model but optimistic about generalisation.

| substrate @ speed mm/day | detected | rate | 95 % CI (exact) | 95 % lower bound | delay h median (min-max) |
|---|---|---|---|---|---|
| cobweb @ 1 | 0/3 | 0.00 | [0.00, 0.71] | 0.00 | n/a |
| cobweb @ 10 | 0/3 | 0.00 | [0.00, 0.71] | 0.00 | n/a |
| cobweb @ 3 | 0/3 | 0.00 | [0.00, 0.71] | 0.00 | n/a |
| green_mycelium @ 1 | 2/3 | 0.67 | [0.09, 0.99] | 0.14 | 38 (22-53, n=2) |
| green_mycelium @ 10 | 3/3 | 1.00 | [0.29, 1.00] | 0.37 | 15 (12-23, n=3) |
| green_mycelium @ 3 | 3/3 | 1.00 | [0.29, 1.00] | 0.37 | 22 (11-72, n=3) |
| green_peat @ 1 | 2/3 | 0.67 | [0.09, 0.99] | 0.14 | -20 (-47-8, n=2) |
| green_peat @ 10 | 3/3 | 1.00 | [0.29, 1.00] | 0.37 | 21 (16-21, n=3) |
| green_peat @ 3 | 3/3 | 1.00 | [0.29, 1.00] | 0.37 | 9 (-10-62, n=3) |
| teal_peat @ 1 | 0/3 | 0.00 | [0.00, 0.71] | 0.00 | n/a |
| teal_peat @ 10 | 0/3 | 0.00 | [0.00, 0.71] | 0.00 | n/a |
| teal_peat @ 3 | 0/3 | 0.00 | [0.00, 0.71] | 0.00 | n/a |

| speed mm/day | detected | rate | 95 % CI (exact) | 95 % lower bound | delay h median (min-max) |
|---|---|---|---|---|---|
| 1 | 4/12 | 0.33 | [0.10, 0.65] | 0.12 | 15 (-47-53, n=4) |
| 3 | 6/12 | 0.50 | [0.21, 0.79] | 0.25 | 16 (-10-72, n=6) |
| 10 | 6/12 | 0.50 | [0.21, 0.79] | 0.25 | 18 (12-23, n=6) |

| start position | detected | rate | 95 % CI (exact) | 95 % lower bound | delay h median (min-max) |
|---|---|---|---|---|---|
| centre | 6/12 | 0.50 | [0.21, 0.79] | 0.25 | 12 (-47-22, n=6) |
| corner | 4/12 | 0.33 | [0.10, 0.65] | 0.12 | 42 (21-72, n=4) |
| edge | 6/12 | 0.50 | [0.21, 0.79] | 0.25 | 16 (8-53, n=6) |

Spread of detection delay over start positions (max - min, hours; small = grid-position independent):

- green_mycelium @ 10: 11 h
- green_mycelium @ 1: 31 h
- green_mycelium @ 3: 61 h
- green_peat @ 10: 5 h
- green_peat @ 1: 55 h
- green_peat @ 3: 72 h

## CAM2 (test)

### False alarms on the no-mold run

| no-mold runs | camera-weeks | false-alarm episodes | per week | two-sided 95 % CI | one-sided 95 % upper bound |
|---|---|---|---|---|---|
| 1 | 2.43 | 11 | 4.53 | [2.26, 8.10] | 7.50 |

Episodes are runs of identical ALARM_* status; an alarm latch hides later false alarms until `ack`, so the count is a lower count if the latch is never cleared.

### Per-event detection

Overall 16/36 events detected (rate 0.44, 95 % CI [0.28, 0.62], lower bound 0.30); 0 events never reached A_min and are excluded. Events within a group are start positions (centre / edge / corner), not independent replicates of the world: the intervals are exact for the binomial model but optimistic about generalisation.

| substrate @ speed mm/day | detected | rate | 95 % CI (exact) | 95 % lower bound | delay h median (min-max) |
|---|---|---|---|---|---|
| cobweb @ 1 | 0/3 | 0.00 | [0.00, 0.71] | 0.00 | n/a |
| cobweb @ 10 | 0/3 | 0.00 | [0.00, 0.71] | 0.00 | n/a |
| cobweb @ 3 | 0/3 | 0.00 | [0.00, 0.71] | 0.00 | n/a |
| green_mycelium @ 1 | 2/3 | 0.67 | [0.09, 0.99] | 0.14 | 26 (-11-64, n=2) |
| green_mycelium @ 10 | 3/3 | 1.00 | [0.29, 1.00] | 0.37 | 17 (13-23, n=3) |
| green_mycelium @ 3 | 3/3 | 1.00 | [0.29, 1.00] | 0.37 | 24 (-3-74, n=3) |
| green_peat @ 1 | 2/3 | 0.67 | [0.09, 0.99] | 0.14 | -48 (-65--30, n=2) |
| green_peat @ 10 | 3/3 | 1.00 | [0.29, 1.00] | 0.37 | 17 (17-20, n=3) |
| green_peat @ 3 | 3/3 | 1.00 | [0.29, 1.00] | 0.37 | -11 (-20-59, n=3) |
| teal_peat @ 1 | 0/3 | 0.00 | [0.00, 0.71] | 0.00 | n/a |
| teal_peat @ 10 | 0/3 | 0.00 | [0.00, 0.71] | 0.00 | n/a |
| teal_peat @ 3 | 0/3 | 0.00 | [0.00, 0.71] | 0.00 | n/a |

| speed mm/day | detected | rate | 95 % CI (exact) | 95 % lower bound | delay h median (min-max) |
|---|---|---|---|---|---|
| 1 | 4/12 | 0.33 | [0.10, 0.65] | 0.12 | -20 (-65-64, n=4) |
| 3 | 6/12 | 0.50 | [0.21, 0.79] | 0.25 | 10 (-20-74, n=6) |
| 10 | 6/12 | 0.50 | [0.21, 0.79] | 0.25 | 17 (13-23, n=6) |

| start position | detected | rate | 95 % CI (exact) | 95 % lower bound | delay h median (min-max) |
|---|---|---|---|---|---|
| centre | 6/12 | 0.50 | [0.21, 0.79] | 0.25 | -7 (-65-17, n=6) |
| corner | 4/12 | 0.33 | [0.10, 0.65] | 0.12 | 41 (17-74, n=4) |
| edge | 6/12 | 0.50 | [0.21, 0.79] | 0.25 | 18 (-30-64, n=6) |

Spread of detection delay over start positions (max - min, hours; small = grid-position independent):

- green_mycelium @ 10: 10 h
- green_mycelium @ 1: 75 h
- green_mycelium @ 3: 77 h
- green_peat @ 10: 3 h
- green_peat @ 1: 35 h
- green_peat @ 3: 79 h
