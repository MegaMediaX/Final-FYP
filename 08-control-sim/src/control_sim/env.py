"""Physical environment seen by the model. Mutable on purpose: tests change it mid-run."""
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

SOIL_DRY_RAW = 4095  # .ino line 177: raw value of 0 % soil moisture
SOIL_IN_AIR = (4095, 4095)  # probes in air read fully dry -> 0 %


@dataclass
class Environment:
    """None means the sensor does not answer (reads as NaN / -127 / no reply)."""

    dht: Optional[Tuple[float, float]] = (80.0, 20.0)  # (humidity %, temperature C)
    ds_temps: List[Optional[float]] = field(default_factory=lambda: [20.0, 20.0])
    soil_raw: Tuple[int, int] = (2500, 2500)  # about 50-60 % wet; tests override
    co2: Optional[int] = 600  # ppm; None = no reply from MH-Z14A

    def all_air_sensors_err(self) -> None:
        self.dht = None
        self.ds_temps = [None for _ in self.ds_temps]
