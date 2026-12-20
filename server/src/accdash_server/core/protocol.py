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
    env: tuple[float, float, str | None] | None = None,  # air C, track C, grip status name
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
    if env is not None:
        frame["env"] = {"air_c": round(env[0], 1), "track_c": round(env[1], 1)}
        if env[2] is not None:
            frame["env"]["grip"] = env[2]  # green|fast|optimum|greasy|damp|wet|flooded
    if pressure_psi is not None and core_temp_c is not None:
        frame["tyres"] = {
            w: {"pressure_psi": round(p, 2), "core_temp_c": round(t, 1)}
            for w, p, t in zip(WHEELS, pressure_psi, core_temp_c)
        }
    return frame
