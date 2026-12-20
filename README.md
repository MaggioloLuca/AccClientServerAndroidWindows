# ACC Live Dashboard (Windows server → Android app)

Live telemetry dashboard for **Assetto Corsa Competizione**. A server on the
Windows gaming PC reads ACC telemetry and streams it over the LAN to a native
Android app, which finds the PC automatically.

> Status: server and Android app both work end to end with the mock source (discovery, 30 Hz stream, tyre cards, flag banner). Not yet verified against real ACC.

## Decisions

| Topic | Decision |
|---|---|
| PC | Windows 11 Pro 25H2, wired Ethernet, Python 3.14 installed |
| Phone | Nothing Phone (1), Android 15, Wi-Fi, same home LAN (single client) |
| Android client | **Native app**, Kotlin + Jetpack Compose, installed on the phone (no browser/PWA) |
| Server | Python, FastAPI + uvicorn, WebSocket stream, `zeroconf` for mDNS |
| Discovery | mDNS service `_accdash._tcp.local.` plus UDP broadcast beacon as fallback |
| MVP data | **Deliberately minimal**: live tyre temperatures and pressures (4 wheels) plus the current flag (yellow, blue...), from ACC shared memory. A single simple screen, nothing else for now |
| Update rate | 30 Hz |
| Later | Broadcasting API (port 9000, `broadcasting.json` already working), standings, fuel, laps |
| Secrets | The `broadcasting.json` connection password lives in server config only, never in this repo |

## Architecture

```
┌──────────────────────── Windows PC ─────────────────────────┐
│  ACC                                                        │
│   ├─ Shared memory (acpmf_physics/graphics/static)   <- MVP │
│   └─ UDP Broadcasting API (port 9000)               <- later│
│            │                                                │
│     [ reader ] -> [ normalizer ] -> [ hub ]                 │
│                                       ├─ WebSocket /live    │
│                                       ├─ REST /api/*        │
│                                       └─ mDNS + UDP beacon  │
└──────────────────────────────┬──────────────────────────────┘
                               │ Wi-Fi LAN
┌──────────────────────────────▼──────────────────────────────┐
│ Android app: NsdManager discovery -> WebSocket -> Compose UI│
└─────────────────────────────────────────────────────────────┘
```

- The server **must run on the same Windows machine as ACC** (shared memory).
- The server publishes **normalized, versioned JSON** frames; the app never
  sees ACC's raw structs.
- It must handle "ACC not running" and "in menu" gracefully.
- A mock mode generates fake telemetry so development works without the game.

## Project structure

```
AccClientServerAndroidWindows/
├── README.md
├── docs/                  # protocol.md, architecture notes, ACC field map
├── protocol/              # JSON Schema + sample frames shared by both sides
├── server/                # Windows host (Python)
│   ├── pyproject.toml
│   ├── src/accdash_server/
│   │   ├── main.py        # uvicorn entrypoint
│   │   ├── config.py
│   │   ├── acc/           # shared memory reader, ctypes structs, (later) broadcasting
│   │   ├── core/          # normalizer, client fan-out hub
│   │   ├── net/           # WebSocket, REST, discovery
│   │   └── mock/          # fake telemetry source
│   └── tests/
├── android/               # Android Studio project (Kotlin + Compose)
└── tools/                 # mock_client.py, session recorder
```

> **Not yet tested against real ACC:** ambient/track temperature and grip status (`env`) and lap data
> (`laps`: current/last/best/session-best with sector splits, delta). They are covered by
> unit tests built from the documented protocol only. Verify with `tools/acc_probe.py`
> while driving, and compare with the in-game HUD. Sector colours (purple = session-best sector, green = own best, yellow = slower) are also unverified.

## Milestones

1. **Server MVP**: read tyre temps/pressures from ACC shared memory, print to console.
2. **Mock mode**: fake telemetry source, no game needed.
3. **Streaming**: WebSocket `/live` at 30 Hz, verified with a CLI client in `tools/`.
4. **Discovery**: mDNS advertise + UDP beacon fallback, Windows Firewall rule.
5. **Android MVP**: install Android Studio, discover, connect, show 4-wheel tyre temps and pressures.
6. **Dashboard v1**: tyre wear, fuel, lap timing, flags.
7. **Broadcasting API**: standings, gaps, session info.
8. **Polish**: reconnect handling, themes, packaged server `.exe`, optional tray icon.

## Prerequisites

- [x] Python 3.14 on the PC (to be verified against `zeroconf`/`uvicorn`; fall back to 3.12/3.13 if needed)
- [ ] Android Studio (needed from milestone 5)
- [ ] Developer options + USB debugging enabled on the phone (milestone 5)

## Open questions

- JSON vs binary frames: start with JSON, optimize only if measured necessary.
- mDNS reliability on the home router and Android multicast handling; the UDP beacon covers failures.
- Authentication: open on the LAN for now; a pairing token can come later.

## Development

Android release build (standalone app, no debugger or USB needed afterwards):
`android\gradlew assembleRelease` (use Android Studio's JDK as `JAVA_HOME`), then install
`android/app/build/outputs/apk/release/app-release.apk` with `adb install -r`. Signing uses
`android/keystore.properties` + the keystore in `%USERPROFILE%\.accdash\` (both git-ignored,
**back them up**: a different key forces an uninstall before updating). R8 shrinking is disabled
because the shrunk release crashed at launch.

Android (development): open `android/` in Android Studio, plug in the phone (USB debugging on) and press Run. Colour thresholds live at the top of `ui/DashboardScreen.kt`.

```powershell
cd server
python -m venv .venv
.venv\Scripts\pip install -e ".[dev]"
.venv\Scripts\python -m pytest                       # tests
.venv\Scripts\python -m accdash_server.main --mock   # fake telemetry, no ACC
.venv\Scripts\python -m accdash_server.main          # real ACC shared memory
.venv\Scripts\python ..\tools\mock_client.py         # print rate/latency/tyres
```

Verify lap/temperature data against the game (run while driving):
`server\.venv\Scripts\python tools\acc_probe.py`

Lap data uses ACC's Broadcasting API; host/port/password are read from your own
`Documents\Assetto Corsa Competizione\Config\broadcasting.json` (override with
`ACCDASH_ACC_HOST`, `ACCDASH_ACC_UDP_PORT`, `ACCDASH_ACC_PASSWORD`).

Colours and ranges (flags, tyres, delta, sectors) live in `server/theme.ini`; edits show up on the
phone within ~3 s, no rebuild. Defaults are mirrored in `android/.../model/Theme.kt`.
Double-click `server\run_mock.bat` for fake data or `server\run_server.bat` for real ACC.

Env overrides: `ACCDASH_PORT` (8765), `ACCDASH_RATE_HZ` (30), `ACCDASH_MOCK=1`.
Protocol: [docs/protocol.md](docs/protocol.md).
