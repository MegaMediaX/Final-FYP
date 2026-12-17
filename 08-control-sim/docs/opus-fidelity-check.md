# Independent fidelity check: control_sim model vs automatic_control_code.ino

Date: 2026-12-17. Reviewer: Opus (independent second read, WP1).
Source read as text only (never compiled, run or uploaded):
`00-inbox-raw/extracted/Fyp-balamand/sensorcode/automatic_control_code/automatic_control_code.ino` (520 lines).
Model checked: `src/control_sim/{firmware,sensors,cstr,board,env}.py`, `tests/`, `docs/findings.md`, `docs/traceability.md`.
Model and sketch were not edited. The model test suite was run (85 passed) and a few extra probes were run against the model from the scratchpad (results quoted below).

## Verdict

- **Control logic, parser, relay pins and timers: no logic mismatch found.** Every rule in lines 333-465 and 492-520 is reproduced, including uint32 millis() subtraction, hysteresis direction (`>` vs `>=`), force flags, C-string/NUL behaviour, 7-character truncation, `toupper`, `atoi` (whitespace, sign, trailing junk) and integer soil arithmetic.
- **All four headline risks (R1-R4) and the three extra parser findings are real properties of the .ino text**, not model artefacts. One correction: R4's headline figure ("about 1 s") is wrong. The code gives about 2 s (see R4 below).
- **Use in a report:** acceptable as *supporting evidence*: an executable reading of the source, independently checked line by line. It is **not proof of hardware behaviour**. Do not write that the firmware "was tested" or "was shown on the board". Suggested wording: "A behavioural model of the sketch, checked line by line against the source, reproduces R1-R4; timings are in millis() and are approximate (±0.1-0.5 s at boot)."

## Mismatches and unmodelled behaviour (severity-ranked)

No HIGH or CRITICAL mismatches. Everything below is a simplification that does not change any relay decision under the conditions the tests use.

| # | Sev | .ino lines | Model | What differs | Effect on conclusions |
|---|-----|-----------|-------|--------------|-----------------------|
| M1 | MEDIUM (wording) | 478-490, 84, 143, 291, 411 | `Firmware._setup` | The model starts millis() at exactly 0 and setup takes no time apart from `delay(500)`. On the board, millis() is already some ms when `setup()` starts, the OneWire search and `setResolution` in `dsScan` (72-80) take time, and ROM/bootloader time before millis() starts is not counted at all. | Boot timings (pump 1.0 s, cooler 2.0 s) are millis() values, not "after power-on". If setup overhead after the delay exceeds about 500 ms, the first control tick falls before the DS18B20 is ready and the cooler starts at about first-loop + 1 s (about 1.5-2.3 s). The order of events and the risk are unchanged. findings.md says "after power-on": change it to "of millis()". |
| M2 | LOW | 308-321 | `Co2.update` | The UART frame (0xFF 0x86 sync, 9 bytes, checksum on line 316) is reduced to reply / no reply. A bad checksum fails at about 10 ms, where the model only fails on the 200 ms timeout (323). | Same state outcome (`co2Fail`). Checksum or framing faults are not tested. |
| M3 | LOW | 229-236 | `Soil.update` | Ten ADC samples averaged with int truncation, from one constant raw value. ADC noise and nonlinearity are not modelled. | Equivalent for a constant input. |
| M4 | LOW | 112, 157, 418-432, 475, 508 | all | The C code uses `float`, the model uses Python double. DS18B20 values are not quantised to 1/16 C. | No threshold crossing differs: all thresholds are whole numbers, DHT22 0.1-step values round to the same float side, and DS 1/16 steps are exact. `%.2f` text could differ on exact .xx5 ties in log lines only. |
| M5 | LOW | 375, board reset | `Board.reset` | Assumes the relay inputs read OFF while GPIOs are high-Z during reset and boot (from the comment on line 338). Bootloader time is the user-chosen `down_ms`. | Hardware assumption, not verified. It affects only the length of the OFF gap in S6 (about 2 s plus boot time). |
| M6 | LOW | 486, 198-204, 290 | `_setup` | `soilBegin()` and the ABC-off write are not called. | No relay effect. Pin 26 (soil power) is not logged. |
| M7 | INFO | 139/163, 275/284 | `Dht22`, `Co2` | The uint8 fail counters wrap at 256. The model uses unbounded ints. | No effect: the state is already ERR when the counter wraps. |
| M8 | INFO | 89, 148, 296, 408, 448, 500 | `Firmware.loop` | One `now` per loop instead of one millis() call per function. The step is 10-100 ms, against a real loop() at kHz rate. | Timings are quantised to dt. The tests allow for this, for example ±1.1 s on the 10-min lockout. |
| M9 | INFO | all millis() uses | `Firmware.__init__` | `ms` always starts at 0, so a boot near the 2^32 wrap cannot be set up directly, and no test covers wrap. The arithmetic is correct: `u32()` is applied to every difference, which I confirmed with a probe (see X6). | Wrap is modelled correctly but not tested. |
| M10 | INFO | 443 | `serial_write` | The model RX buffer is unbounded. The board has a 256-byte buffer and can drop bytes. | Irrelevant for the scenarios. |

Lines checked and found exact (no finding): relay pins 18/19/23/25 and polarity (333-338, 368-370); OFF-before-pinMode boot (372-378); pre-aged 30 s and 3 min timers with uint32 wrap (379-381); setFan/setHum/setCool guards, with `minTime` chosen from the *current* state (384-399); startPump fields (400-404); pump end timed before the MANUAL return (409-410); 1 s tick with `ctrlLast` starting at 0 (411-412); fan hysteresis, reason text and both-lost force (415-421); humidifier forced off on DHT loss (424-426); cooler DHT then DS then NaN force (429-432); pump trigger, `pumpEverRun`, and lockout counted from pulse *start* (435-437); parser (442-463), including `len==0` checked on the raw buffer, so a lone NUL line still enters MANUAL; summary formats (474-519); DS cadence, validity window, rescan 10 s after the last request (88-120); DHT 2 s first read, 5 s cadence, 3-fail ERR with stale values kept meanwhile (147-169); soil first-read shortcut, 150 ms settle, 60 s interval and rounding (212-246); CO2 1 s first request, 5 s cadence, 200 ms timeout, 3 min warm-up (287-328).

Model probes I ran (dt = 1 ms): cooler rising edge 2000 ms and pump rising edge 1000 ms (hot, dry soil); with no DS18B20 the cooler starts at 3000 ms (it waits for the DHT22 read at 2.5 s). Parser: `P 5`, `p5x` → 5 s pulse; `P+30` → 30 s; `P31`, `P00` → unknown but MANUAL; `\0` line → MANUAL, prints `CMD,unknown=`; `A\0X` → AUTO; `P0000100` → 10 s pulse with `cmd=P000010`. All of these match C semantics for lines 445-461.

## Headline risks: are they in the .ino?

| Risk | Present in .ino? | Evidence (lines) | Note |
|------|------------------|------------------|------|
| R1 any non-`A` line → MANUAL | YES | 449 only exact `A`; 450 sets `manualMode` before lookup; 462 `continue` skips the 463 MODE line; 410 skips every rule | Correct as written. No timeout (nothing in 407-465 clears it). |
| R2 pump pulse after every reset | YES | 366 `pumpEverRun` is RAM; 436 lockout only if `pumpEverRun`; 196/216 first soil read with no 60 s wait | Pulse at the first tick ≥1000 ms of millis(). Correct. |
| R3 ERR cutoff only when both redundant inputs fail | YES | header 30 vs 421 (`!co2Valid && !rhValid`), 429-430 (DHT → DS → NaN) | Humidifier (424) and pump (435) do cut off on loss of their single sensor. Correct. |
| R4 cooler start skips 3 min min-OFF at boot | YES, but the time is about 2 s, not 1 s | 381 pre-aged `coolChanged`; 84 DS ready at about 800 ms after dsBegin; 411 tick at 1000/2000 ms | The tick at 1.0 s still sees NaN (DS not ready), so the start is at the 2.0 s tick. 3.0 s if no DS probe. Change the headline to "about 2 s". |

Extra findings (from R1 in findings.md):
1. `H0` (or any command) freezes all other automatic rules: real (450 + 410).
2. NUL inside a line ends the string, so `A\0junk` = `A`: real (445 stores the byte; `strcmp` on 449 stops at NUL). A NUL-only line also enters MANUAL.
3. An 8-character `P0000100` is cut to `P000010` and accepted as a 10 s pulse: real (`buf[8]`, the guard on 445 keeps 7 characters; `atoi` on 459-460).

All three are properties of the source.

## Additional real risks seen in the .ino (not in findings.md)

| # | Sev | Lines | Risk |
|---|-----|-------|------|
| X1 | MEDIUM | 182, 233, 435-437 | **An open soil probe reads as "dry", not as a fault.** Only raw < 50 is a fault. A probe pulled out of the casing reads about 4095 (0 %). A broken AO wire leaves GPIO34/35 floating (these pins have no internal pulls) and can read high. Either way the pump pulses every 10 min indefinitely, with no cap on total water and no float switch. The model can show this (`SOIL_IN_AIR`). |
| X2 | MEDIUM | 450 + 297, 415 | **A reboot loop faster than 3 min disables CO2 control completely.** `co2WarmingUp` restarts at every boot, so with resets less than 3 min apart the fans never respond to CO2. This adds to R2 (extra watering) and R4 (cooler cycling) in the same supply-fault scenario. |
| X3 | MEDIUM | 455-456, 451-454 | **Manual `C1`/`C0` bypass the Peltier 3 min min-ON/OFF** (`force=true`), and F/H bypass the 30 s. The test `test_manual_c1_c0_bypass_min_times` exists but the risk is not listed in findings.md. |
| X4 | LOW-MED | 457-461 | Manual `P`/`P<n>` ignore the soil reading and the 10 min lockout. Repeated `P30` lines can water without limit. The pulse also restarts the AUTO lockout from that moment. |
| X5 | LOW | 163-167 | After a DHT22 failure the last good RH/T are still used for control for 2 more reads (about 10 s) before ERR. |
| X6 | LOW | 297; 386, 391, 397, 436 | **millis() wrap (2^32 ms = 49.7 days):** `co2WarmingUp` becomes true again for 3 min once every 49.7 days of uptime (I confirmed this in the model: `warming_up` = True at start + 2^32 + 1000 ms). Min-time guards can likewise block a needed switch for up to 30 s, 3 min or 10 min if the last change was 49.7 days earlier. |
| X7 | LOW (design) | 10, 429 | The backup temperature is the DS18B20 "container" average, judged against air thresholds (24/21 C). It is a different quantity from air temperature. |
| X8 | INFO | 337-338 | ON/OFF polarity depends on the CH1-CH4 jumpers being on HIGH and on 3.3 V being enough for the 5 V opto inputs. If a jumper is on LOW, everything is inverted, including "OFF at boot". This is a hardware check and out of scope for the model. |

## Recommended edits to findings.md (for the author, not done here)
- R4: "about 1 s" → "about 2 s of millis() (1.5-2.3 s depending on setup time; 3 s without DS18B20)". Replace "after power-on" with "of millis()" throughout.
- Add X1-X3 as risks, and say in the scope note that the model is a hand re-implementation checked by a second reader, not executed firmware.
- traceability.md: the rows can now be marked "independently checked (Opus, 2026-12-17)".
