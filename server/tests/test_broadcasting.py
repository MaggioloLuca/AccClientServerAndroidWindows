import json
import struct
import time

from accdash_server.acc import broadcasting as bc
from accdash_server.acc import structs


def pack_str(s: str) -> bytes:
    b = s.encode()
    return struct.pack("<H", len(b)) + b


def pack_lap(ms, splits, invalid=False, car=3) -> bytes:
    return (struct.pack("<iHHB", ms, car, 0, len(splits))
            + b"".join(struct.pack("<i", s) for s in splits)
            + struct.pack("<BBBB", invalid, 1, 0, 0))


def car_update(car, delta, best, last, current, laps=4) -> bytes:
    return (struct.pack("<BHHBBfffBHHHHfi", 3, car, 0, 1, 5, 0, 0, 0, 1, 120, 2, 1, 500, 0.4, delta)
            + best + last + current + struct.pack("<H", laps))


def realtime_update(focused, replay=False) -> bytes:
    b = struct.pack("<BHHBBffi", 2, 1, 1, 10, 3, 1000.0, 2000.0, focused)
    b += pack_str("set1") + pack_str("cam")
    b += struct.pack("<B", replay) + (struct.pack("<ff", 1, 2) if replay else b"")
    b += struct.pack("<fBBBBB", 40000.0, 24, 31, 0, 0, 0)
    return b + pack_lap(88100, [28700, 31200, 28200])


def test_struct_offsets_env():
    assert structs.SPageFilePhysics.airTemp.offset == 288
    assert structs.SPageFilePhysics.roadTemp.offset == 292


def test_lap_maxint_becomes_none():
    lap = bc.read_lap(bc.Reader(pack_lap(bc.INT_MAX, [29000, bc.INT_MAX])))
    assert lap == {"ms": None, "splits": [29000, None, None], "invalid": False}
    assert bc.lap_to_wire({"ms": None, "splits": [None] * 3, "invalid": False}) is None


def test_realtime_update_with_and_without_replay():
    for replay in (False, True):
        u = bc.parse_realtime_update(realtime_update(7, replay))
        assert u["focused"] == 7 and (u["ambient_c"], u["track_c"]) == (24, 31)
        assert u["session_best"]["splits"] == [28700, 31200, 28200]


def test_car_update():
    best = pack_lap(88800, [29000, 31500, 28300])
    last = pack_lap(89950, [29200, 31900, 28850])
    cur = pack_lap(45000, [29100, bc.INT_MAX, bc.INT_MAX])
    data = car_update(7, -123, best, last, cur)
    assert bc.parse_car_index(data) == 7
    u = bc.parse_car_update(data)
    assert u["delta_ms"] == -123 and u["laps"] == 4
    assert u["best"]["ms"] == 88800
    assert u["current"]["splits"] == [29100, None, None]


class FakeTransport:
    def __init__(self):
        self.sent = []

    def sendto(self, data, addr):
        self.sent.append(data)


def make_client():
    c = bc.BroadcastClient("127.0.0.1", 9000, "pw")
    c.transport = FakeTransport()
    return c


def test_client_filters_focused_car_and_snapshots():
    c = make_client()
    lap = pack_lap(1000, [500, bc.INT_MAX, bc.INT_MAX])
    c.datagram_received(realtime_update(7), None)
    c.datagram_received(car_update(2, 999, lap, lap, lap), None)  # other car: ignored
    assert c.snapshot() == {}
    c.datagram_received(car_update(7, -50, lap, lap, lap), None)
    laps = c.snapshot()["laps"]
    assert laps["delta_ms"] == -50 and laps["session_best"]["ms"] == 88100
    c._car_t -= 5  # data goes stale
    assert c.snapshot() == {}


def test_registration_result():
    c = make_client()
    ok = struct.pack("<BiBB", 1, 42, 1, 0) + pack_str("")
    c.datagram_received(ok, None)
    assert c.state == "connected" and c.connection_id == 42
    assert c.transport.sent[-1] == struct.pack("<Bi", 10, 42)
    bad = struct.pack("<BiBB", 1, -1, 0, 1) + pack_str("Wrong password")
    c.datagram_received(bad, None)
    assert c.state == "rejected" and c.connection_id is None


def test_register_packet_layout():
    p = bc.register_packet("me", "pw", 50)
    assert p[:2] == bytes([1, 4])
    assert struct.unpack_from("<i", p, 2 + 2 + 2 + 2 + 2)[0] == 50


def test_read_utf16_broadcasting_json(tmp_path):
    data = {"updListenerPort": 9000, "connectionPassword": "x", "commandPassword": ""}
    f = tmp_path / "broadcasting.json"
    f.write_bytes(json.dumps(data).encode("utf-16"))
    assert bc.read_broadcasting_json(f) == data
    f.write_bytes(json.dumps(data).encode("utf-16-le"))
    assert bc.read_broadcasting_json(f) == data
    f.write_text(json.dumps(data), encoding="utf-8")
    assert bc.read_broadcasting_json(f) == data


def test_sector_colours_and_session_reset():
    c = make_client()
    c.datagram_received(realtime_update(7), None)  # also seeds session-best sectors 28700/31200/28200
    best = pack_lap(88800, [29000, 31500, 28300])
    last = pack_lap(89950, [29200, 31900, 28850])

    def send(cur_ms, splits, last_pkt=last):
        cur = pack_lap(cur_ms, splits + [bc.INT_MAX] * (3 - len(splits)))
        c.datagram_received(car_update(7, 0, best, last_pkt, cur), None)
        return [s["state"] for s in c.snapshot()["laps"]["sectors"]]

    # 10 s into the lap: S1 28 600 beats session best (28 700) -> purple; rest pending
    assert send(10_000, [28_600]) == ["purple", "pending", "pending"]
    # S2 31 400: slower than session (31 200), personal best is 31 500 -> green
    assert send(40_000, [28_600, 31_400]) == ["purple", "green", "pending"]
    # S2 32 000 would be slower than own best 31 400 -> yellow
    assert send(40_000, [28_600, 32_000]) == ["purple", "yellow", "pending"]
    # a new session clears the trackers
    new_session = realtime_update(7)
    new_session = new_session[:1] + struct.pack("<H", 9) + new_session[3:]
    c.datagram_received(new_session, None)
    assert c.pb_sectors == [None] * 3 and c.snapshot() == {}


def test_lap_completion_freezes_time_and_sectors_but_not_delta():
    c = make_client()
    c.datagram_received(realtime_update(7), None)  # session best lap 88100
    best = pack_lap(88800, [29000, 31500, 28300])

    def send(laps, cur_ms, last_ms, delta, invalid=False, best_pkt=best):
        last = pack_lap(last_ms, [29000, 31500, last_ms - 60500], invalid)
        cur = pack_lap(cur_ms, [bc.INT_MAX] * 3)
        c.datagram_received(car_update(7, delta, best_pkt, last, cur, laps), None)
        return c.snapshot()["laps"]

    laps = send(4, 40_000, 89_000, 100)
    assert laps["lap_time"] == {"ms": 40_000, "frozen": False, "state": "live"}
    # lap counter ticks: freeze shows the finished lap, delta stays live
    laps = send(5, 300, 88_000, -250)
    assert laps["lap_time"] == {"ms": 88_000, "frozen": True, "state": "purple"}  # <= session best 88 100
    assert laps["delta_ms"] == -250 and laps["sectors"][2]["ms"] == 27_500
    assert send(5, 900, 88_500, 5)["lap_time"]["state"] == "green"   # beats own best 88 800, not session
    assert send(5, 900, 89_500, 5)["lap_time"]["state"] == "yellow"  # slower than own best
    assert send(5, 900, 88_000, 5, invalid=True)["lap_time"]["state"] == "invalid"
    c._freeze_until -= 10  # freeze over: running lap time again, delta untouched
    laps = send(5, 6_000, 88_000, 77)
    assert laps["lap_time"] == {"ms": 6_000, "frozen": False, "state": "live"} and laps["delta_ms"] == 77


def test_no_freeze_when_rejoining_without_completing_a_lap():
    c = make_client()
    c.datagram_received(realtime_update(7), None)
    lap = pack_lap(88_000, [29_000, 31_500, 27_500])
    cur = pack_lap(1_000, [bc.INT_MAX] * 3)
    c.datagram_received(car_update(7, 0, lap, lap, cur, 6), None)  # first sight of the car
    assert c.snapshot()["laps"]["lap_time"]["frozen"] is False
