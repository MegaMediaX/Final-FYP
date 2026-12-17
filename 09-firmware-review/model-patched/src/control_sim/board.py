"""Test bench: absolute clock, pin log and reset handling around Firmware instances."""
from typing import List, Optional, Tuple

from .env import Environment
from .firmware import RELAY_COOLER_PIN, RELAY_FANS_PIN, RELAY_HUMIDIFIER_PIN, RELAY_PUMP_PIN, Firmware, Patches

RELAY_PINS = (RELAY_HUMIDIFIER_PIN, RELAY_FANS_PIN, RELAY_PUMP_PIN, RELAY_COOLER_PIN)


class Board:
    """Absolute time (ms since the first power-on), GPIO edge log, power-cycle / reset."""

    def __init__(self, env: Optional[Environment] = None, dt_ms: int = 10, patches: Optional[Patches] = None):
        self.patches = patches
        self.env = env or Environment()
        self.dt_ms = dt_ms
        self.abs_ms = 0  # time at which the current firmware session booted
        self.levels = {p: 0 for p in RELAY_PINS}
        self.edges: List[Tuple[int, int, int]] = []  # (abs_ms, pin, level) changes only
        self.boots: List[int] = []
        self.fw = self._boot()

    def _on_write(self, pin: int, level: int, board_ms: int) -> None:
        if self.levels.get(pin) != level:
            self.levels[pin] = level
            self.edges.append((self.abs_ms + board_ms, pin, level))

    def _boot(self) -> Firmware:
        self.boots.append(self.abs_ms)
        return Firmware(self.env, self._on_write, self.patches)

    def run(self, ms: int) -> None:
        self.fw.run(ms, self.dt_ms)

    def now(self) -> int:
        return self.abs_ms + self.fw.ms

    def reset(self, down_ms: int = 0) -> None:
        """Watchdog/brown-out/EN-button reset: RAM lost, pins float LOW (relays OFF) while down."""
        self.abs_ms += self.fw.ms + down_ms
        for pin in RELAY_PINS:
            if self.levels[pin]:
                self.levels[pin] = 0
                self.edges.append((self.abs_ms - down_ms, pin, 0))
        self.fw = self._boot()

    # ---- queries used by tests
    def pin(self, pin: int) -> int:
        return self.levels[pin]

    def rising_edges(self, pin: int) -> List[int]:
        return [t for t, p, lv in self.edges if p == pin and lv == 1]

    def falling_edges(self, pin: int) -> List[int]:
        return [t for t, p, lv in self.edges if p == pin and lv == 0]

    def lines(self) -> List[str]:
        return [s for _, s in self.fw.serial_out]
