"""Fake telemetry so the stack runs without ACC."""
from __future__ import annotations

import math
import time

from ..core.protocol import telemetry_frame


class MockSource:
    def __init__(self) -> None:
        self._seq = 0
        self._t0 = time.monotonic()

    def close(self) -> None:
        pass

    def read(self) -> dict:
        self._seq += 1
        t = time.monotonic() - self._t0
        pressure, temp = [], []
        for i in range(4):
            pressure.append(27.5 + 1.2 * math.sin(t / 7 + i))
            temp.append(85 + 15 * math.sin(t / 5 + i * 0.7))
        flag = ("none", "yellow", "none", "blue")[int(t / 5) % 4]  # cycles every 5 s
        return telemetry_frame(self._seq, "live", pressure, temp, flag)
