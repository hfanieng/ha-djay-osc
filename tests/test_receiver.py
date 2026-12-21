"""Exercise djay messages on loopback without Home Assistant."""

import asyncio
from pathlib import Path
import socket
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components/djay_osc"))
from receiver import Deck, Receiver, listen


def string(value):
    data = value.encode() + b"\0"
    return data + bytes(-len(data) % 4)


def message(number, field, value, tag="f"):
    address = f"/djay/turntable{number}/{field}"
    data = string(value) if tag == "s" else struct.pack(">" + tag, value)
    return string(address) + string("," + tag) + data


def bundle(*packets):
    return b"#bundle\0" + bytes(8) + b"".join(
        struct.pack(">I", len(p)) + p for p in packets
    )


class ReceiverTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.receiver = Receiver()
        self.addCleanup(self.receiver.connection_lost, None)

    def send(self, *messages):
        self.receiver.datagram_received(bundle(*messages), None)

    async def test_crossfade(self):
        self.send(
            message(1, "song/title", "Écho", "s"),
            message(1, "song/artist", "Demo", "s"),
            message(1, "song/duration", 180),
            message(1, "song/bpm", 124),
            message(1, "playback/bpm", 125.5),
            message(1, "playback/playing", 1),
            bundle(message(2, "playback/playing", 1, "i")),
        )
        self.send(message(1, "playback/time", 170.5))
        deck = self.receiver.decks[1]
        self.assertEqual((deck.title, deck.artist), ("Écho", "Demo"))
        self.assertEqual((deck.base_bpm, deck.bpm, deck.remaining), (124, 125.5, 9.5))
        self.assertTrue(deck.playing)
        self.assertEqual(self.receiver.decks[2], Deck(playing=True))
        self.send(message(2, "playback/playing", 0))
        self.assertFalse(self.receiver.decks[2].playing)

    async def test_track_change_and_unload(self):
        self.send(message(1, "song/loaded", 1), message(1, "song/title", "A", "s"),
                  message(1, "song/artist", "Old", "s"), message(1, "playback/time", 12))
        self.send(message(1, "song/title", "B", "s"))
        self.assertEqual(self.receiver.decks[1], Deck(loaded=True, title="B"))
        self.send(message(1, "song/loaded", 0), message(1, "playback/time", 0))
        self.assertEqual(self.receiver.decks[1], Deck(loaded=False))

    async def test_ignored_messages(self):
        self.send(message(1, "song/album", "Ignored", "s"))
        self.assertEqual(self.receiver.accepted, 0)
        self.send(message(3, "playback/time", 1), message(4, "song/loaded", 1),
                  message(1, "playback/beat", 3), message(2, "song/title", 8))
        self.assertFalse(self.receiver.decks)

    async def test_invalid_bundle_never_partially_applied(self):
        deep = bundle()
        for _ in range(18):
            deep = bundle(deep)
        for bad in (deep, b"oops", message(2, "playback/time", float("nan")),
                    message(1, "playback/time", 1)[:-4], b"#bundle\0"):
            self.send(message(1, "song/loaded", 1), bad)
        self.assertEqual(self.receiver.invalid, 5)
        self.assertFalse(self.receiver.decks)

    async def test_udp_timeout_and_rebind(self):
        host = "127.0.0.1"
        transport, receiver = await listen(host, 0)
        address = transport.get_extra_info("sockname")
        try:
            with self.assertRaises(OSError):
                await listen(*address)
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
                sender.sendto(message(2, "playback/bpm", 128), address)
            async with asyncio.timeout(1):
                while not receiver.decks:
                    await asyncio.sleep(.01)
            self.assertEqual(receiver.decks[2].bpm, 128)
            await asyncio.sleep(1.6)
            self.assertFalse(receiver.decks)
        finally:
            transport.close()
        await asyncio.sleep(0)
        reopened, _ = await listen(*address)
        reopened.close()
