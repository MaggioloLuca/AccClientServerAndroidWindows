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
        env = (24 + math.sin(t / 30), 31 + math.sin(t / 30), ("green", "fast", "optimum", "greasy", "damp", "wet", "flooded")[int(t / 4) % 7])
        return telemetry_frame(self._seq, "live", pressure, temp, flag, env)


class MockLaps:
    """Fake 90 s lap with sector splits, a best lap and a wobbling delta."""
    LAP_S = 90.0
    SECTORS_MS = [29_000, 31_500, 28_300]  # best lap = 88 800 ms

    def __init__(self) -> None:
        self._t0 = time.monotonic()

    def snapshot(self) -> dict:
        t = time.monotonic() - self._t0
        n, into = int(t // self.LAP_S), (t % self.LAP_S) * 1000
        splits, acc = [], 0
        for s in self.SECTORS_MS[:2]:
            splits.append(int(s * 1.01) if into >= acc + s * 1.01 else None)
            acc += s * 1.01
        best = {"ms": sum(self.SECTORS_MS), "splits": list(self.SECTORS_MS), "invalid": False}
        last = {"ms": 89_950, "splits": [29_200, 31_900, 28_850], "invalid": False}
        states = ["purple", "green", "yellow"]
        sectors = [{"ms": s, "state": states[(n + i) % 3]} if s is not None
                   else {"ms": None, "state": "pending"} for i, s in enumerate(splits + [None])]
        return {"laps": {
            "sectors": sectors,
            "delta_ms": int(400 * math.sin(t / 4)),
            "number": n,
            "current": {"ms": int(into), "splits": splits + [None], "invalid": False},
            "last": last if n else None,
            "best": best,
            "session_best": {"ms": 88_100, "splits": [28_700, 31_200, 28_200], "invalid": False},
        }}
