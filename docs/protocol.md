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

- `env` (optional): `{"air_c": 24.1, "track_c": 31.0, "grip": "optimum"}`, from shared memory. `grip` is the track grip status shown in the ACC HUD: `green` | `fast` | `optimum` | `greasy` | `damp` | `wet` | `flooded`.
- `laps` (optional, only while ACC's Broadcasting API is connected and the player's car is updating):
  ```json
  "laps": {
    "delta_ms": -123,
    "number": 4,
    "current":      {"ms": 45123, "splits": [29100, null, null], "invalid": false},
    "last":         {"ms": 89950, "splits": [29200, 31900, 28850], "invalid": false},
    "best":         {"ms": 88800, "splits": [29000, 31500, 28300], "invalid": false},
    "sectors": [{"ms": 29100, "state": "purple"}, {"ms": null, "state": "pending"}, {"ms": null, "state": "pending"}],
    "session_best": {"ms": 88100, "splits": [28700, 31200, 28200], "invalid": false}
  }
  ```
  `best` is the player's best lap of the session, `session_best` the fastest lap of any car.
  `splits` are sector times in ms (null = not completed yet); any lap object may be `null`.
  `sectors`: 3 boxes for the dashboard. `state` is `pending` | `yellow` (slower than own best sector) | `green` (own best) | `purple` (session-best sector). Best sectors are tracked per sector by the server, not per lap; right after the line the finished lap is shown for 4 s.
  `lap_time`: what the big lap time shows, `{"ms": 88000, "frozen": true, "state": "purple"}`. For 5 s after a lap is completed (the lap counter increments) it is `frozen` and shows the finished lap, with `state` = `purple` (<= fastest lap of the session) | `green` (<= your best lap) | `yellow` (slower) | `invalid`; otherwise it is the running lap with `state` `live`. `sectors` freeze the same way. `delta_ms` is never frozen.
  `delta_ms` is the live delta to `best` (negative = faster). All times are milliseconds.
- `status`: `live` | `paused` | `replay` | `off` (ACC not running or in menu; `tyres` is then absent).
- `flag`: `none` | `blue` | `yellow` | `black` | `white` | `checkered` | `penalty` | `green` | `orange` (ACC graphics page).
- `t`: server Unix time in seconds; `seq` increments per frame.
- Wheel order FL, FR, RL, RR. Pressure in PSI, temperature in Celsius (client converts units).

## REST
- `GET /api/info`: name, protocol version, rate, mock flag, client count.
- `GET /api/theme`: contents of `server/theme.ini` as JSON (`{section: {key: "#RRGGBB" | number}}`), re-read on every request; the app polls it every 3 s.
- `GET /api/latest`: last frame.
