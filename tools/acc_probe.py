r"""Verify lap/temperature data against the real game. Run while driving in ACC:

    server\.venv\Scripts\python tools\acc_probe.py

Prints, once a second: shared-memory temps vs the Broadcasting API temps (they
should agree), plus the live lap data. Compare with the in-game HUD.
"""
import asyncio
import json
import sys

from accdash_server.acc import broadcasting
from accdash_server.acc.shared_memory import SharedMemorySource


async def main() -> None:
    cfg = broadcasting.read_broadcasting_json()
    print(f"broadcasting.json: port {cfg['updListenerPort']} ({broadcasting.broadcasting_json_path()})")
    client, task = await broadcasting.start_client("127.0.0.1", None, None)
    mem = SharedMemorySource()
    try:
        while True:
            await asyncio.sleep(1)
            frame = mem.read()
            print(f"\n[broadcast: {client.state} {client.error}] status={frame['status']} focused={client.focused}")
            print(f"  shared memory env : {frame.get('env')}")
            print(f"  broadcast env     : {client.env}  (ambient, track; integers)")
            print(f"  laps: {json.dumps(client.snapshot().get('laps'), indent=None)}")
    finally:
        task.cancel()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(0)
