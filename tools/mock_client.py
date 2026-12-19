r"""Debug client: connects to the server and prints rate/latency/tyres.

    server\.venv\Scripts\python tools\mock_client.py [ws://host:8765/live]
"""
import asyncio
import json
import sys
import time

try:
    import websockets
except ImportError:
    sys.exit("Missing 'websockets'. Run with the server venv: "
             "server\\.venv\\Scripts\\python tools\\mock_client.py")


async def stream(url: str) -> None:
    async with websockets.connect(url) as ws:
        print(f"connected to {url}")
        n, t0 = 0, time.monotonic()
        async for msg in ws:
            frame = json.loads(msg)
            n += 1
            if time.monotonic() - t0 >= 1:
                age_ms = (time.time() - frame["t"]) * 1000
                print(f"{n} msg/s  age={age_ms:.1f}ms  status={frame['status']}  flag={frame['flag']}")
                for w, d in frame.get("tyres", {}).items():
                    print(f"   {w}: {d['pressure_psi']:.2f} psi  {d['core_temp_c']:.1f} C")
                n, t0 = 0, time.monotonic()


async def main(url: str) -> None:
    while True:
        try:
            await stream(url)
        except (OSError, websockets.WebSocketException) as exc:
            print(f"cannot reach {url} ({exc!r}); is the server running? retrying in 2s")
            await asyncio.sleep(2)


if __name__ == "__main__":
    try:
        asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "ws://127.0.0.1:8765/live"))
    except KeyboardInterrupt:
        pass
