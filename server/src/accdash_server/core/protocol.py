"""Wire format. Keep in sync with docs/protocol.md (and the Android app)."""
from __future__ import annotations

import time
from typing import Any

from ..config import PROTOCOL_VERSION

WHEELS = ("FL", "FR", "RL", "RR")


def telemetry_frame(
    seq: int,
    status: str,
    pressure_psi: list[float] | None,
    core_temp_c: list[float] | None,
    flag: str = "none",
) -> dict[str, Any]:
    """status: 'live' | 'paused' | 'replay' | 'off' (ACC not running / in menu)."""
    frame: dict[str, Any] = {
        "v": PROTOCOL_VERSION,
        "type": "telemetry",
        "seq": seq,
        "t": round(time.time(), 3),
        "status": status,
        "flag": flag,
    }
    if pressure_psi is not None and core_temp_c is not None:
        frame["tyres"] = {
            w: {"pressure_psi": round(p, 2), "core_temp_c": round(t, 1)}
            for w, p, t in zip(WHEELS, pressure_psi, core_temp_c)
        }
    return frame
