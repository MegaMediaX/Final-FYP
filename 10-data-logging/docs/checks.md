# Checks (plan.md steps 2-6, 8)

Status: PASS, FAIL, WARN (weak evidence or known firmware risk), NODATA (log does not cover it).
Thresholds in `src/fyplog/targets.py`, overridable on the CLI (`--t-max 26`, `--min-fraction 0.9`, ...).

| Step | Check | Rule |
|---|---|---|
| 2 fans | fans.manual_commands | F1 then fan=1 and F0 then fan=0 in the next CTRL |
| 3 humidifier | humidifier.manual_commands | H1/H0 likewise |
| 4 pump | pump.manual_pulse | P / P<n> then pump=1 seen (WARN if a 5 s pulse falls between prints) |
| | pump.lockout_10min | AUTO pulses at least 600 s after the previous pulse, also across a reset |
| | pump.only_when_dry | AUTO pulse only with soil < 60 % |
| | pump.boot_pulse | WARN if an AUTO pulse occurs within 600 s of a boot banner |
| 5 cooler | cooler.thresholds | AUTO ON only above 24.0 C, OFF only at or below 21.0 C |
| | cooler.min_times_3min | ON and OFF periods at least 180 s (a reset restarts the OFF period, so ON right after reset = FAIL) |
| | cooler.pulldown_25_to_18 | time from >= 25 C to <= 18 C (reported) |
| 6 auto | auto.temp_18_25, auto.rh_85_90, auto.co2_below_1000 | at least 95 % of AUTO samples in band (CO2 ignores warm-up and ERR) |
| | auto.run_length | at least 1 h of AUTO data for "a full run" (WARN if shorter) |
| | relay.fan_hysteresis | ON only if CO2 > 1000 or RH > 95; OFF only if CO2 < 800 and RH < 90 |
| | relay.humidifier_85_90 | ON only below 85 %, OFF only at or above 90 % |
| | relay.failsafe_err | humidifier/cooler/fans not ON for 2 consecutive samples while their sensor is ERR |
| | relay.co2_warmup_ignored | fanWhy never contains CO2 while co2warm=1 |
| | auto.no_unknown_commands, auto.manual_time | WARN if the log contains CMD,unknown or MANUAL time |
| 8 pull-down | pulldown.time_to_band | time from first sample above 25 C to back at or below 25 C |
| | pulldown.hold_18_25 | at least 95 % of samples from that point stay in 18-25 C |

Not covered: step 7 (Wi-Fi), and current/fuse measurements (not in the serial text).
