"""Inspect local OSC reception without printing or persisting track metadata."""

import argparse
import asyncio
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components/djay_osc"))
from const import DEFAULT_PORT
from receiver import listen


async def monitor(port: int, seconds: int) -> None:
    transport, receiver = await listen("127.0.0.1", port)
    try:
        for _ in range(seconds):
            await asyncio.sleep(1)
            print(f"Accepted {receiver.accepted}, invalid {receiver.invalid}", flush=True)
            for number, deck in sorted(receiver.decks.items()):
                print(
                    f"Deck {number} position={deck.position} playing={deck.playing} "
                    f"bpm={deck.bpm} duration={deck.duration} "
                    f"title={bool(deck.title)} artist={bool(deck.artist)} "
                    f"album={bool(deck.album)}",
                    flush=True,
                )
    finally:
        transport.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--seconds", type=int, default=10)
    args = parser.parse_args()
    try:
        asyncio.run(monitor(args.port, args.seconds))
    except OSError as err:
        parser.exit(1, f"Could not listen on 127.0.0.1 UDP port {args.port} ({err})\n")
