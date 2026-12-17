"""Pass/fail thresholds. Defaults mirror the CONTROL SETTINGS block of the firmware and plan.md."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Targets:
    t_min: float = 18.0            # chamber range 18-25 C
    t_max: float = 25.0
    rh_min: float = 85.0           # RH 85-90 %
    rh_max: float = 90.0
    co2_max: int = 1000            # CO2 below 1000 ppm
    co2_fan_on: int = 1000
    co2_fan_off: int = 800
    rh_fan_on: float = 95.0
    rh_fan_off: float = 90.0
    rh_hum_on: float = 85.0
    rh_hum_off: float = 90.0
    t_cool_on: float = 24.0
    t_cool_off: float = 21.0
    soil_pump_on: int = 60
    pump_lockout_s: float = 600.0
    cooler_min_s: float = 180.0
    boot_holdoff_s: float = 600.0
    round_tol: float = 0.05        # airT and rh are printed with 1 decimal
    sample_tol_s: float = 5.0      # ALL/CTRL are printed every 5 s
    min_fraction: float = 0.95     # share of samples that must be in band
    min_run_s: float = 3600.0      # "a full run" for step 6
    pulldown_start_c: float = 25.0
    pulldown_target_c: float = 18.0
