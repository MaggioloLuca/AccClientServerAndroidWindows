import ctypes

from fastapi.testclient import TestClient

from accdash_server.acc import structs
from accdash_server.config import Config
from accdash_server.core.protocol import telemetry_frame
from accdash_server.main import create_app


def test_graphics_flag_offset():
    assert structs.SPageFileGraphicHead.flag.offset == 1224
    assert structs.SPageFileGraphicHead.trackGripStatus.offset == 1556


def test_struct_offsets():
    # Offsets from the documented AC/ACC physics layout.
    assert structs.SPageFilePhysics.wheelsPressure.offset == 88
    assert structs.SPageFilePhysics.tyreCoreTemperature.offset == 152


def test_frame_shape():
    f = telemetry_frame(1, "live", [27.0] * 4, [90.0] * 4)
    assert f["tyres"]["FL"] == {"pressure_psi": 27.0, "core_temp_c": 90.0}
    assert f["flag"] == "none"
    g = telemetry_frame(3, "live", [27.0] * 4, [90.0] * 4, "none", (24.0, 31.0, "optimum"))
    assert g["env"] == {"air_c": 24.0, "track_c": 31.0, "grip": "optimum"}
    assert "grip" not in telemetry_frame(4, "live", None, None, "none", (24.0, 31.0, None))["env"]
    assert structs.GRIP_STATUS[2] == "optimum"
    assert "tyres" not in telemetry_frame(2, "off", None, None)


def test_mock_websocket_stream():
    app = create_app(Config(mock=True, rate_hz=60))
    with TestClient(app) as client:
        with client.websocket_connect("/live") as ws:
            frames = [ws.receive_json() for _ in range(3)]
        assert [f["seq"] for f in frames] == sorted(f["seq"] for f in frames)
        assert "flag" in frames[0]
        assert frames[0]["status"] == "live" and set(frames[0]["tyres"]) == {"FL", "FR", "RL", "RR"}
        assert client.get("/api/info").json()["mock"] is True
