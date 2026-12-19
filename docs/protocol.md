# Wire protocol (v1)

## Discovery
- **mDNS**: service `_accdash._tcp.local.`, TXT `v=1`, `path=/live`, port = server port (default 8765).
- **UDP beacon** (fallback): JSON broadcast every 2 s to port `47800`:
  `{"accdash":1,"name":"ACC Dashboard","port":8765,"path":"/live"}` (sender IP = server IP).

## Live stream
`ws://<host>:8765/live`, server -> client only, one text JSON frame per tick (30 Hz).

```json
{
  "v": 1, "type": "telemetry", "seq": 1042, "t": 1797682673.471,
  "status": "live", "flag": "none",
  "tyres": {
    "FL": {"pressure_psi": 27.6, "core_temp_c": 88.2},
    "FR": {...}, "RL": {...}, "RR": {...}
  }
}
```

- `status`: `live` | `paused` | `replay` | `off` (ACC not running or in menu; `tyres` is then absent).
- `flag`: `none` | `blue` | `yellow` | `black` | `white` | `checkered` | `penalty` | `green` | `orange` (ACC graphics page).
- `t`: server Unix time in seconds; `seq` increments per frame.
- Wheel order FL, FR, RL, RR. Pressure in PSI, temperature in Celsius (client converts units).

## REST
- `GET /api/info`: name, protocol version, rate, mock flag, client count.
- `GET /api/latest`: last frame.
