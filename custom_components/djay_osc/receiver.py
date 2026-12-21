"""Receive the two Automix decks without a bridge or Home Assistant imports."""

import asyncio
from dataclasses import dataclass, replace
import math
import re
import struct

_ADDRESS = re.compile(r"/djay/turntable([12])/(.+)")
_FIELDS = {
    "song/loaded": "loaded",
    "song/title": "title",
    "song/artist": "artist",
    "song/duration": "duration",
    "song/bpm": "base_bpm",
    "playback/bpm": "bpm",
    "playback/time": "position",
    "playback/playing": "playing",
}


@dataclass(frozen=True, slots=True)
class Deck:
    """Last reported values, with times in seconds."""

    loaded: bool | None = None
    playing: bool | None = None
    title: str | None = None
    artist: str | None = None
    position: float | None = None
    duration: float | None = None
    bpm: float | None = None
    base_bpm: float | None = None

    @property
    def remaining(self) -> float | None:
        if self.position is None or self.duration is None:
            return None
        return max(0.0, self.duration - self.position)

    def updated(self, fields: dict) -> "Deck":
        if fields.get("loaded") is False:
            return Deck(loaded=False)
        if self.loaded is False and not fields.get("loaded"):
            if not fields.keys() & {"title", "artist", "duration"}:
                return self
            return Deck(**fields)
        if any(
            key in fields and getattr(self, key) and fields[key] != getattr(self, key)
            for key in ("title", "artist")
        ):
            return replace(Deck(loaded=self.loaded), **fields)
        return replace(self, **fields)


def _string(packet: bytes, start: int) -> tuple[str, int]:
    end = packet.index(0, start)
    offset = (end + 4) & ~3
    if offset > len(packet) or any(packet[end:offset]):
        raise ValueError("Invalid OSC padding")
    return packet[start:end].decode("utf-8"), offset


def _decode(packet: bytes, updates: dict, depth: int) -> None:
    if depth > 16 or len(packet) % 4:
        raise ValueError("Invalid OSC packet")
    if packet.startswith(b"#bundle\0"):
        if len(packet) < 16:
            raise ValueError("Missing timetag")
        offset = 16  # djay sends current state. Apply the whole bundle on arrival.
        while offset < len(packet):
            size = struct.unpack_from(">I", packet, offset)[0]
            offset += 4
            if not size or offset + size > len(packet):
                raise ValueError("Invalid OSC element size")
            _decode(packet[offset:offset + size], updates, depth + 1)
            offset += size
        return

    address, offset = _string(packet, 0)
    match = _ADDRESS.fullmatch(address)
    if not match or not (key := _FIELDS.get(match[2])):
        return
    tag, offset = _string(packet, offset)
    if key in {"title", "artist"}:
        if tag != ",s":
            return
        text, offset = _string(packet, offset)
        value = text.strip() or None
    else:
        if tag not in (",i", ",f"):
            return
        value = struct.unpack_from(">" + tag[1], packet, offset)[0]
        offset += 4
        if not math.isfinite(value):
            raise ValueError("Non-finite OSC value")
        if key in {"loaded", "playing"}:
            if value not in (0, 1):
                return
            value = bool(value)
        elif value < 0 or (key != "position" and value == 0):
            value = None
    if offset != len(packet):
        raise ValueError("Unexpected OSC data")
    updates.setdefault(int(match[1]), {})[key] = value


class Receiver(asyncio.DatagramProtocol):
    """Keep immutable snapshots in memory. Never log received payloads."""

    def __init__(self) -> None:
        self.decks: dict[int, Deck] = {}
        self.accepted = 0
        self.invalid = 0
        self._timeouts: dict[int, asyncio.TimerHandle] = {}

    def datagram_received(self, data, addr):
        updates = {}
        try:
            _decode(data, updates, 0)
        except (ValueError, struct.error):
            self.invalid += 1
            return
        if not updates:
            return
        self.accepted += 1
        for number, fields in updates.items():
            self.decks[number] = self.decks.get(number, Deck()).updated(fields)
            if number in self._timeouts:
                self._timeouts[number].cancel()
            self._timeouts[number] = asyncio.get_running_loop().call_later(
                1.5, self.decks.pop, number, None
            )

    def connection_lost(self, exc):
        for timer in self._timeouts.values():
            timer.cancel()
        self._timeouts.clear()
        self.decks.clear()


async def listen(host: str, port: int) -> tuple[asyncio.DatagramTransport, Receiver]:
    """Bind exclusively. The caller owns the transport and must close it."""
    return await asyncio.get_running_loop().create_datagram_endpoint(
        Receiver, local_addr=(host, port)
    )
