"""Fan-out of telemetry frames to connected WebSocket clients."""
from __future__ import annotations

import asyncio
import json
import time
from typing import Protocol

from fastapi import WebSocket


class Source(Protocol):
    def read(self) -> dict: ...
    def close(self) -> None: ...


class Hub:
    def __init__(self, source: Source, rate_hz: float, extras=None) -> None:
        self.source = source
        self.extras = extras  # object with snapshot() -> dict merged into every frame
        self.period = 1.0 / rate_hz
        self.clients: set[WebSocket] = set()
        self.latest: dict | None = None

    async def run(self) -> None:
        """Sample at a fixed rate and broadcast to every client."""
        next_tick = time.monotonic()
        while True:
            frame = self.source.read()
            if self.extras is not None:
                frame.update(self.extras.snapshot())
            self.latest = frame
            if self.clients:
                await self._broadcast(json.dumps(frame, separators=(",", ":")))
            next_tick += self.period
            delay = next_tick - time.monotonic()
            if delay > 0:
                await asyncio.sleep(delay)
            else:  # fell behind; don't try to catch up with a burst
                next_tick = time.monotonic()
                await asyncio.sleep(0)

    async def _broadcast(self, text: str) -> None:
        clients = list(self.clients)
        results = await asyncio.gather(
            *(asyncio.wait_for(c.send_text(text), timeout=1.0) for c in clients),
            return_exceptions=True,
        )
        for client, res in zip(clients, results):
            if isinstance(res, Exception):
                self.clients.discard(client)
