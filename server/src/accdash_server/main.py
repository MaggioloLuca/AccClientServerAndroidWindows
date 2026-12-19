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
from .core.theme import load_theme
from .net.discovery import Discovery, local_ipv4_addresses


def create_app(cfg: Config) -> FastAPI:
    extras = None
    if cfg.mock:
        from .mock.source import MockLaps, MockSource
        source, extras = MockSource(), MockLaps()
    else:
        from .acc.shared_memory import SharedMemorySource
        source = SharedMemorySource()
    hub = Hub(source, cfg.rate_hz, extras)
    discovery = Discovery(cfg)

    @contextlib.asynccontextmanager
    async def lifespan(_: FastAPI):
        task = asyncio.create_task(hub.run())
        bc_task = None
        if not cfg.mock:
            try:
                from .acc import broadcasting
                port = int(cfg.acc_udp_port) if cfg.acc_udp_port else None
                hub.extras, bc_task = await broadcasting.start_client(
                    cfg.acc_host, port, cfg.acc_password or None)
            except Exception as exc:  # lap data is optional; tyres/flags still work
                print(f"[warn] lap data disabled (broadcasting): {exc!r}")
        try:
            await discovery.start()
        except Exception as exc:  # discovery is best-effort; the server still works by IP
            print(f"[warn] discovery failed: {exc!r}")
        yield
        task.cancel()
        if bc_task:
            bc_task.cancel()
            await asyncio.gather(bc_task, return_exceptions=True)
            if hub.extras.transport:
                hub.extras.transport.close()
        await discovery.stop()
        source.close()

    app = FastAPI(title="ACC Dashboard Server", lifespan=lifespan)

    @app.get("/api/info")
    async def info():
        return {"name": cfg.service_name, "protocol": PROTOCOL_VERSION,
                "rate_hz": cfg.rate_hz, "mock": cfg.mock, "clients": len(hub.clients)}

    @app.get("/api/theme")
    async def theme():
        return load_theme()  # re-read on every request so edits apply live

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
