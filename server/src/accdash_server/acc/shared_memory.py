"""Reads ACC telemetry from Windows shared memory."""
from __future__ import annotations

import ctypes
import mmap
import sys
import time

from ..core.protocol import telemetry_frame
from . import structs

_STATUS = {
    structs.AC_OFF: "off",
    structs.AC_REPLAY: "replay",
    structs.AC_LIVE: "live",
    structs.AC_PAUSE: "paused",
}


STALE_AFTER_S = 1.0  # live but physics packetId frozen this long => ACC is gone


class SharedMemorySource:
    """Opens the ACC mappings lazily; returns an 'off' frame while ACC is absent."""

    def __init__(self) -> None:
        self._phys: mmap.mmap | None = None
        self._gfx: mmap.mmap | None = None
        self._seq = 0
        self._last_packet = -1
        self._last_change = time.monotonic()

    def _open(self) -> bool:
        if sys.platform != "win32":
            return False
        if self._phys and self._gfx:
            return True
        try:
            self._phys = mmap.mmap(
                -1, ctypes.sizeof(structs.SPageFilePhysics), tagname=structs.PHYSICS_MAP
            )
            self._gfx = mmap.mmap(
                -1, ctypes.sizeof(structs.SPageFileGraphicHead), tagname=structs.GRAPHICS_MAP
            )
            return True
        except OSError:
            self.close()
            return False

    def close(self) -> None:
        for m in (self._phys, self._gfx):
            if m:
                m.close()
        self._phys = self._gfx = None

    def read(self) -> dict:
        self._seq += 1
        if not self._open():
            return telemetry_frame(self._seq, "off", None, None)
        assert self._phys and self._gfx
        self._gfx.seek(0)
        gfx = structs.SPageFileGraphicHead.from_buffer_copy(
            self._gfx.read(ctypes.sizeof(structs.SPageFileGraphicHead))
        )
        status = _STATUS.get(gfx.status, "off")
        if status != "live":
            self._last_change = time.monotonic()  # paused/replay legitimately freeze packetId
        if status == "off":
            return telemetry_frame(self._seq, status, None, None)
        self._phys.seek(0)
        p = structs.SPageFilePhysics.from_buffer_copy(
            self._phys.read(ctypes.sizeof(structs.SPageFilePhysics))
        )
        if p.packetId != self._last_packet:
            self._last_packet = p.packetId
            self._last_change = time.monotonic()
        elif status == "live" and time.monotonic() - self._last_change > STALE_AFTER_S:
            # ACC exited without clearing the mapping; our handle keeps stale data alive.
            self.close()  # release it so a new ACC session gets a fresh mapping
            return telemetry_frame(self._seq, "off", None, None)
        return telemetry_frame(
            self._seq, status, list(p.wheelsPressure), list(p.tyreCoreTemperature),
            structs.FLAGS.get(gfx.flag, "none"),
            (p.airTemp, p.roadTemp, structs.GRIP_STATUS.get(gfx.trackGripStatus)),
        )
