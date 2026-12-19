"""Entrypoint: `accdash-server [--mock]` or `python -m accdash_server.main`."""
from __future__ import annotations

import argparse
import asyncio
import contextlib
import dataclasses
import json

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from .config import PROTOCOL_VERSION, Config
from .core.hub import Hub
from .net.discovery import Discovery, local_ipv4_addresses


def create_app(cfg: Config) -> FastAPI:
    if cfg.mock:
        from .mock.source import MockSource
        source = MockSource()
    else:
        from .acc.shared_memory import SharedMemorySource
        source = SharedMemorySource()
    hub = Hub(source, cfg.rate_hz)
    discovery = Discovery(cfg)

    @contextlib.asynccontextmanager
    async def lifespan(_: FastAPI):
        task = asyncio.create_task(hub.run())
        try:
            await discovery.start()
        except Exception as exc:  # discovery is best-effort; the server still works by IP
            print(f"[warn] discovery failed: {exc!r}")
        yield
        task.cancel()
        await discovery.stop()
        source.close()

    app = FastAPI(title="ACC Dashboard Server", lifespan=lifespan)

    @app.get("/api/info")
    async def info():
        return {"name": cfg.service_name, "protocol": PROTOCOL_VERSION,
                "rate_hz": cfg.rate_hz, "mock": cfg.mock, "clients": len(hub.clients)}

    @app.get("/api/latest")
    async def latest():
        return hub.latest or {}

    @app.websocket("/live")
    async def live(ws: WebSocket):
        await ws.accept()
        hub.clients.add(ws)
        try:
            while True:
                await ws.receive_text()  # ignore input; detects disconnects
        except WebSocketDisconnect:
            pass
        finally:
            hub.clients.discard(ws)

    return app


def run() -> None:
    parser = argparse.ArgumentParser(description="ACC dashboard server")
    parser.add_argument("--mock", action="store_true", help="fake telemetry, no ACC needed")
    parser.add_argument("--port", type=int)
    parser.add_argument("--rate", type=float, help="updates per second")
    args = parser.parse_args()

    cfg = Config()
    overrides = {"mock": args.mock or cfg.mock}
    if args.port:
        overrides["port"] = args.port
    if args.rate:
        overrides["rate_hz"] = args.rate
    cfg = dataclasses.replace(cfg, **overrides)

    print(f"ACC dashboard server ({'MOCK' if cfg.mock else 'ACC shared memory'}) "
          f"@ {cfg.rate_hz:g} Hz")
    for ip in local_ipv4_addresses():
        print(f"  ws://{ip}:{cfg.port}/live")
    uvicorn.run(create_app(cfg), host=cfg.host, port=cfg.port, log_level="warning")


if __name__ == "__main__":
    run()
