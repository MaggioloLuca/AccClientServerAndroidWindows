"""LAN discovery: mDNS service plus a UDP broadcast beacon fallback."""
from __future__ import annotations

import asyncio
import json
import socket

from zeroconf import IPVersion, ServiceInfo
from zeroconf.asyncio import AsyncZeroconf

from ..config import MDNS_SERVICE_TYPE, PROTOCOL_VERSION, Config


def local_ipv4_addresses() -> list[str]:
    addrs = set()
    for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
        ip = info[4][0]
        if not ip.startswith("127."):
            addrs.add(ip)
    return sorted(addrs)


class Discovery:
    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self._zc: AsyncZeroconf | None = None
        self._info: ServiceInfo | None = None
        self._beacon: asyncio.Task | None = None

    async def start(self) -> None:
        addrs = local_ipv4_addresses()
        host = socket.gethostname()
        self._info = ServiceInfo(
            MDNS_SERVICE_TYPE,
            f"{self.cfg.service_name}.{MDNS_SERVICE_TYPE}",
            addresses=[socket.inet_aton(a) for a in addrs],
            port=self.cfg.port,
            properties={"v": str(PROTOCOL_VERSION), "path": "/live"},
            server=f"{host}.local.",
        )
        self._zc = AsyncZeroconf(ip_version=IPVersion.V4Only)
        await self._zc.async_register_service(self._info)
        self._beacon = asyncio.create_task(self._beacon_loop())

    async def stop(self) -> None:
        if self._beacon:
            self._beacon.cancel()
        if self._zc and self._info:
            await self._zc.async_unregister_service(self._info)
            await self._zc.async_close()

    async def _beacon_loop(self) -> None:
        """Broadcast {"accdash":..} every 2 s on the beacon port."""
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.setblocking(False)
        payload = json.dumps(
            {"accdash": PROTOCOL_VERSION, "name": self.cfg.service_name,
             "port": self.cfg.port, "path": "/live"}
        ).encode()
        loop = asyncio.get_running_loop()
        try:
            while True:
                try:
                    await loop.sock_sendto(sock, payload, ("255.255.255.255", self.cfg.beacon_port))
                except OSError:
                    pass  # network down; retry next tick
                await asyncio.sleep(2)
        finally:
            sock.close()
