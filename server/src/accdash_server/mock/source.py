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
    """Fake 90 s lap with sector splits, a best lap and a wobbling delta.
    The first 5 s of every lap after the first freeze the finished lap (lap time + sectors)."""
    LAP_S = 90.0
    FREEZE_MS = 5000
    SECTORS_MS = [29_000, 31_500, 28_300]  # best lap = 88 800 ms
    LAST_SPLITS = [29_200, 31_900, 28_850]

    def __init__(self) -> None:
        self._t0 = time.monotonic()

    def snapshot(self) -> dict:
        t = time.monotonic() - self._t0
        n, into = int(t // self.LAP_S), (t % self.LAP_S) * 1000
        sector_states = ["purple", "green", "yellow"]
        lap_states = ["purple", "green", "yellow", "invalid"]  # cycles lap by lap
        frozen = n > 0 and into < self.FREEZE_MS
        splits = []
        if frozen:
            sectors = [{"ms": s, "state": sector_states[(n + i) % 3]} for i, s in enumerate(self.LAST_SPLITS)]
            lap_time = {"ms": sum(self.LAST_SPLITS), "frozen": True, "state": lap_states[n % 4]}
        else:
            acc = 0
            for s in self.SECTORS_MS[:2]:
                splits.append(int(s * 1.01) if into >= acc + s * 1.01 else None)
                acc += s * 1.01
            sectors = [{"ms": x, "state": sector_states[(n + i) % 3]} if x is not None
                       else {"ms": None, "state": "pending"} for i, x in enumerate(splits + [None])]
            lap_time = {"ms": int(into), "frozen": False, "state": "live"}
        best = {"ms": sum(self.SECTORS_MS), "splits": list(self.SECTORS_MS), "invalid": False}
        last = {"ms": sum(self.LAST_SPLITS), "splits": list(self.LAST_SPLITS), "invalid": False}
        return {"laps": {
            "sectors": sectors,
            "lap_time": lap_time,
            "delta_ms": int(400 * math.sin(t / 4)),  # live, never frozen
            "number": n,
            "current": {"ms": int(into), "splits": (splits + [None] * 3)[:3], "invalid": False},
            "last": last if n else None,
            "best": best,
            "session_best": {"ms": 88_100, "splits": [28_700, 31_200, 28_200], "invalid": False},
        }}
