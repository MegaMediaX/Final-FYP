# Serial line formats (source: automatic_control_code.ino print code, read only)

Board output at 115200 baud. Every 5 s two lines, ALL then CTRL.

    ALL,t1=21.38,t2=18.25,tavg=19.81,airT=20.3,rh=58.1,soil1=0,soil2=0,soil=0,co2=970,co2warm=0
    CTRL,mode=AUTO,fan=1,hum=0,cool=0,pump=0,fanWhy=CO2

| Line | Fields | Notes |
|---|---|---|
| `ALL` | t1,t2,tavg (%.2f C), airT (%.1f C), rh (%.1f %), soil1,soil2,soil (%d %), co2 (%d ppm), co2warm (0/1) | `ERR` = no valid reading (parsed as empty/None). airT and rh are both ERR when the DHT22 fails. |
| `CTRL` | mode=AUTO/MANUAL, fan,hum,cool,pump = 0/1, fanWhy = `-`, `CO2`, `RH`, `CO2+RH` | printed right after ALL |
| `MODE,AUTO` | | reply to command `A` |
| `MODE,MANUAL,cmd=<c>` | | reply to F1 F0 H1 H0 C1 C0 P P0 P<n>; `<c>` is upper-cased, max 7 chars |
| `CMD,unknown=<text>` | | any other input |
| `=== FYP sensor board: automatic control ===` | | boot banner, counted as a reset |

Other boot text (`DS18B20 probes found...`, ESP32 ROM messages, blank lines) is noise and ignored.
Optional timestamp prefixes added by a terminal are accepted: `HH:MM:SS.mmm -> `, `[HH:MM:SS]`, ISO `2026-12-17T10:00:00`.

## Tolerated damage
Partial lines (cut in the middle), garbage before the tag, CR/LF, ERR values. An ALL or CTRL line missing a required
field is dropped and counted (`dropped` in `checks.json`); its neighbour is never attached to the wrong row.

## Ambiguities found (decide with Ameer)
1. `software.md` shows a different, older ALL/CTRL sample (`air=14.9`, no `tavg`/`airT`/`co2warm`, CTRL without `fanWhy`).
   The parser maps `air` to `airT` and marks such rows legacy (counted in `parse.legacy`), but the real firmware prints `airT=`.
2. The board prints no time. Without a terminal timestamp the parser assumes exactly 5.00 s per row, continuous across
   resets. Real spacing can drift; save the capture with timestamps for the report.
3. The pump pulse is 5 s and the print period is 5 s, so `pump=1` may appear in zero, one or two CTRL lines.
   Manual-pulse check gives WARN (not FAIL) when pump=1 is never seen.
4. Any unknown command (typo, line noise) sets MANUAL in the firmware but prints only `CMD,unknown=`, no `MODE` line.
   The only proof is `mode=MANUAL` in the next CTRL. The checks flag `CMD,unknown` as WARN.
5. airT and rh are printed with one decimal, so a true 84.97 shows as 85.0. Threshold checks allow +-0.05.
6. State changes are compared with the previous and current sample, because ALL values and relay state are only
   sampled together every 5 s and the control tick is 1 s. Soil probes refresh only every 60 s (repeated values are normal).
7. The cooler uses airT, else the DS18B20 average tavg (ERR only when both fail). The parser column `temp_ctrl` copies this rule.
8. The pump lockout is RAM-only: a pulse right after a reset is expected from the firmware. It is WARN (boot_pulse),
   and FAIL (lockout_10min) if it comes less than 10 min after the previous pulse.
