"""Server settings, overridable with ACCDASH_* environment variables."""
from __future__ import annotations

import os
from dataclasses import dataclass


def _env(name: str, default: str) -> str:
    return os.environ.get(f"ACCDASH_{name}", default)


@dataclass(frozen=True)
class Config:
    host: str = _env("HOST", "0.0.0.0")
    port: int = int(_env("PORT", "8765"))
    rate_hz: float = float(_env("RATE_HZ", "30"))
    mock: bool = _env("MOCK", "0") == "1"
    beacon_port: int = int(_env("BEACON_PORT", "47800"))
    acc_host: str = _env("ACC_HOST", "127.0.0.1")
    acc_udp_port: str = _env("ACC_UDP_PORT", "")  # empty = use broadcasting.json
    acc_password: str = _env("ACC_PASSWORD", "")  # empty = use broadcasting.json
    service_name: str = _env("NAME", "ACC Dashboard")


PROTOCOL_VERSION = 1
MDNS_SERVICE_TYPE = "_accdash._tcp.local."
