"""ACC UDP Broadcasting API client (protocol v4).

Gives lap data the shared memory doesn't: current/last/best lap with sector
splits, the session-best lap, and the live delta to the player's best lap.
Connection settings come from ACC's own broadcasting.json, so no password
needs to live in this repo.
"""
from __future__ import annotations

import asyncio
import ctypes
import json
import struct
import sys
import time
from pathlib import Path

PROTOCOL_VERSION = 4
INT_MAX = 2147483647

# Outbound
REGISTER, UNREGISTER, REQUEST_ENTRY_LIST = 1, 9, 10
# Inbound
REGISTRATION_RESULT, REALTIME_UPDATE, REALTIME_CAR_UPDATE = 1, 2, 3

STALE_AFTER_S = 2.0       # drop lap data if the car stops updating
SILENT_REREGISTER_S = 5.0  # re-register if ACC went quiet
FREEZE_S = 5.0             # after a lap completes, freeze lap time + sectors this long
OTHER_CAR_EVERY_S = 1.0    # how often to sample other cars' laps for session-best sectors


# ---------------------------------------------------------------- config file
def documents_dir() -> Path:
    if sys.platform == "win32":
        buf = ctypes.create_unicode_buffer(260)
        # CSIDL_PERSONAL = 5: follows OneDrive-redirected Documents folders
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0:
            return Path(buf.value)
    return Path.home() / "Documents"


def broadcasting_json_path() -> Path:
    return documents_dir() / "Assetto Corsa Competizione" / "Config" / "broadcasting.json"


def read_broadcasting_json(path: Path | None = None) -> dict:
    """ACC writes this file as UTF-16; fall back to UTF-8."""
    raw = (path or broadcasting_json_path()).read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16")
    elif b"\x00" in raw:
        text = raw.decode("utf-16-le")
    else:
        text = raw.decode("utf-8-sig")
    return json.loads(text)


# -------------------------------------------------------------------- parsing
class Reader:
    def __init__(self, buf: bytes, pos: int = 0) -> None:
        self.buf, self.pos = buf, pos

    def _take(self, fmt: str):
        (v,) = struct.unpack_from("<" + fmt, self.buf, self.pos)
        self.pos += struct.calcsize("<" + fmt)
        return v

    def u8(self): return self._take("B")
    def u16(self): return self._take("H")
    def i32(self): return self._take("i")
    def f32(self): return self._take("f")

    def string(self) -> str:
        n = self.u16()
        s = self.buf[self.pos:self.pos + n].decode("utf-8", "replace")
        self.pos += n
        return s


def _ms(v: int) -> int | None:
    return None if v == INT_MAX or v < 0 else v


def read_lap(r: Reader) -> dict:
    ms = _ms(r.i32())
    r.u16()  # car index
    r.u16()  # driver index
    splits = [_ms(r.i32()) for _ in range(r.u8())]
    invalid = r.u8() > 0
    r.u8()  # valid for best
    r.u8()  # outlap
    r.u8()  # inlap
    splits = (splits + [None] * 3)[: max(3, len(splits))]
    return {"ms": ms, "splits": splits, "invalid": invalid}


def lap_to_wire(lap: dict | None) -> dict | None:
    """None for laps that carry no information yet."""
    if lap is None or (lap["ms"] is None and all(s is None for s in lap["splits"])):
        return None
    return lap


def parse_realtime_update(data: bytes) -> dict:
    r = Reader(data, 1)
    event_index, session_index = r.u16(), r.u16()
    session_type = r.u8()
    phase = r.u8()
    r.f32(); r.f32()                # session time, session end time
    focused = r.i32()
    r.string(); r.string()          # active camera set, camera
    if r.u8() > 0:                  # replay playing
        r.f32(); r.f32()
    r.f32()                         # time of day
    ambient = r.u8()
    track = r.u8()
    r.u8(); r.u8(); r.u8()          # clouds, rain, wetness (x10)
    best = read_lap(r)
    return {"session_key": (event_index, session_index), "focused": focused, "session_type": session_type, "phase": phase,
            "ambient_c": ambient, "track_c": track, "session_best": best}


def parse_car_index(data: bytes) -> int:
    return struct.unpack_from("<H", data, 1)[0]


def parse_car_update(data: bytes) -> dict:
    r = Reader(data, 1)
    car = r.u16()
    r.u16(); r.u8()                 # driver index, driver count
    r.u8()                          # gear + 2
    r.f32(); r.f32(); r.f32()       # world x, y, yaw
    r.u8()                          # car location
    r.u16()                         # kmh
    position = r.u16()
    r.u16(); r.u16()                # cup position, track position
    r.f32()                         # spline position
    delta = r.i32()
    best = read_lap(r)
    last = read_lap(r)
    current = read_lap(r)
    laps = r.u16()
    return {"car": car, "position": position, "delta_ms": delta,
            "best": best, "last": last, "current": current, "laps": laps}


# --------------------------------------------------------------------- packets
def _string(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack("<H", len(b)) + b


def register_packet(display_name: str, password: str, interval_ms: int, command_password: str = "") -> bytes:
    return (struct.pack("<BB", REGISTER, PROTOCOL_VERSION) + _string(display_name)
            + _string(password) + struct.pack("<i", interval_ms) + _string(command_password))


# ---------------------------------------------------------------------- client
class BroadcastClient(asyncio.DatagramProtocol):
    def __init__(self, host: str, port: int, password: str, interval_ms: int = 50) -> None:
        self.addr = (host, port)
        self.password = password
        self.interval_ms = interval_ms
        self.transport: asyncio.DatagramTransport | None = None
        self.connection_id: int | None = None
        self.state = "connecting"   # connecting | connected | rejected
        self.error = ""
        self.focused = -1
        self.session_best: dict | None = None
        self.env: tuple[int, int] | None = None   # broadcast ambient/track, for cross-checking
        self.car: dict | None = None
        self._car_t = 0.0
        self._last_rx = 0.0
        self.pb_sectors: list[int | None] = [None] * 3    # player's best time per sector
        self.session_sectors: list[int | None] = [None] * 3  # best time per sector, any car
        self._session_key = None
        self._laps_seen: int | None = None
        self._freeze_until = 0.0
        self._other_seen: dict[int, float] = {}

    def _observe(self, lap: dict | None, personal: bool) -> None:
        """Fold a lap's valid sector times into the best-sector trackers."""
        if not lap or lap["invalid"]:
            return
        for i, t in enumerate(lap["splits"][:3]):
            if t:
                cur = self.session_sectors[i]
                self.session_sectors[i] = t if cur is None else min(cur, t)
                if personal:
                    cur = self.pb_sectors[i]
                    self.pb_sectors[i] = t if cur is None else min(cur, t)

    def _reset_session(self) -> None:
        self.pb_sectors = [None] * 3
        self.session_sectors = [None] * 3
        self.car = None
        self.session_best = None
        self._laps_seen = None
        self._freeze_until = 0.0
        self._other_seen.clear()

    # --- asyncio plumbing
    def connection_made(self, transport) -> None:
        self.transport = transport

    def error_received(self, exc: Exception) -> None:
        pass  # ICMP "port unreachable" while ACC isn't running

    def datagram_received(self, data: bytes, addr) -> None:
        if not data:
            return
        self._last_rx = time.monotonic()
        try:
            self._handle(data)
        except (struct.error, IndexError):
            pass  # malformed/unexpected packet; keep going

    def _handle(self, data: bytes) -> None:
        kind = data[0]
        if kind == REALTIME_CAR_UPDATE:
            idx = parse_car_index(data)
            now = time.monotonic()
            if idx == self.focused:
                self.car = parse_car_update(data)
                self._car_t = now
                for lap in (self.car["current"], self.car["last"], self.car["best"]):
                    self._observe(lap, personal=True)
                laps = self.car["laps"]
                if self._laps_seen is not None and laps > self._laps_seen:
                    self._freeze_until = now + FREEZE_S  # a lap was just completed
                self._laps_seen = laps
            elif self.focused >= 0 and now - self._other_seen.get(idx, 0.0) > OTHER_CAR_EVERY_S:
                # other cars: sampled slowly, only to learn the session's best sectors
                self._other_seen[idx] = now
                other = parse_car_update(data)
                self._observe(other["last"], personal=False)
                self._observe(other["best"], personal=False)
        elif kind == REALTIME_UPDATE:
            u = parse_realtime_update(data)
            if u["session_key"] != self._session_key:
                self._session_key = u["session_key"]
                self._reset_session()
            self.focused = u["focused"]
            self.session_best = u["session_best"]
            self._observe(u["session_best"], personal=False)
            self.env = (u["ambient_c"], u["track_c"])
        elif kind == REGISTRATION_RESULT:
            r = Reader(data, 1)
            conn_id, ok = r.i32(), r.u8() > 0
            r.u8()  # read only
            err = r.string()
            if ok:
                self.connection_id, self.state, self.error = conn_id, "connected", ""
                self.transport.sendto(struct.pack("<Bi", REQUEST_ENTRY_LIST, conn_id), self.addr)
            else:
                self.connection_id, self.state, self.error = None, "rejected", err
                print(f"[warn] ACC rejected broadcasting registration: {err!r} "
                      "(check connectionPassword in broadcasting.json)")

    async def run(self) -> None:
        """Keep (re)registering until ACC answers; survives ACC restarts."""
        try:
            while True:
                silent = time.monotonic() - self._last_rx
                if self.connection_id is None or silent > SILENT_REREGISTER_S:
                    if self.connection_id is not None:
                        self.state, self.connection_id = "connecting", None
                    if self.transport:
                        self.transport.sendto(register_packet(
                            "ACC Dashboard", self.password, self.interval_ms), self.addr)
                await asyncio.sleep(2.0)
        finally:
            if self.transport and self.connection_id is not None:
                self.transport.sendto(struct.pack("<Bi", UNREGISTER, self.connection_id), self.addr)

    # --- output
    def _frozen(self, car: dict) -> bool:
        last = car["last"]
        return time.monotonic() < self._freeze_until and bool(last and last["ms"])

    def _lap_state(self, car: dict, lap: dict) -> str:
        """Colour class of a finished lap: invalid | purple | green | yellow."""
        if lap["invalid"]:
            return "invalid"
        sb = self.session_best["ms"] if self.session_best else None
        pb = car["best"]["ms"]
        if sb is not None and lap["ms"] <= sb:
            return "purple"
        if pb is None or lap["ms"] <= pb:
            return "green"
        return "yellow"

    def _lap_time(self, car: dict) -> dict:
        """What the big lap time shows: the running lap, or the finished lap while frozen."""
        if self._frozen(car):
            last = car["last"]
            return {"ms": last["ms"], "frozen": True, "state": self._lap_state(car, last)}
        return {"ms": car["current"]["ms"], "frozen": False, "state": "live"}

    def _sectors(self, car: dict) -> list[dict]:
        """Three boxes: pending / yellow (slower than own best) / green (own best) /
        purple (session best). Right after the line, show the lap just finished."""
        cur, last = car["current"], car["last"]
        src = last if self._frozen(car) else cur
        out = []
        for i in range(3):
            t = src["splits"][i] if i < len(src["splits"]) else None
            if t is None:
                out.append({"ms": None, "state": "pending"})
                continue
            sess, pb = self.session_sectors[i], self.pb_sectors[i]
            if src["invalid"]:
                state = "yellow"
            elif sess is None or t <= sess:
                state = "purple"
            elif pb is None or t <= pb:
                state = "green"
            else:
                state = "yellow"
            out.append({"ms": t, "state": state})
        return out

    def snapshot(self) -> dict:
        car = self.car
        if car is None or time.monotonic() - self._car_t > STALE_AFTER_S:
            return {}
        return {"laps": {
            "delta_ms": car["delta_ms"],
            "number": car["laps"],
            "current": lap_to_wire(car["current"]),
            "last": lap_to_wire(car["last"]),
            "best": lap_to_wire(car["best"]),
            "session_best": lap_to_wire(self.session_best),
            "sectors": self._sectors(car),
            "lap_time": self._lap_time(car),
        }}


async def start_client(host: str, port: int | None, password: str | None) -> tuple[BroadcastClient, asyncio.Task]:
    """Build a client from broadcasting.json (unless overridden) and start it."""
    if port is None or password is None:
        cfg = read_broadcasting_json()
        port = port or int(cfg["updListenerPort"])
        password = cfg["connectionPassword"] if password is None else password
    loop = asyncio.get_running_loop()
    client = BroadcastClient(host, port, password)
    await loop.create_datagram_endpoint(lambda: client, local_addr=("0.0.0.0", 0))
    return client, asyncio.create_task(client.run())
