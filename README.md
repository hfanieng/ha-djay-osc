# djay Pro OSC for Home Assistant

Follow an Automix set in [djay Pro](https://www.algoriddim.com/djay) from
Home Assistant. The integration exposes Deck 1 and Deck 2
as two read-only media players, so you can follow both tracks during a crossfade.

> **Early development.** The two players are available for local testing.
> There is no HACS release yet.

## Media players

Home Assistant groups both decks under one **djay Pro** service by
Algoriddim. When upgrading, keep the existing configuration entry so
both players retain their entity IDs and unique IDs.

| Deck information | Home Assistant display |
| --- | --- |
| Track title and artist | Now playing |
| Playing or paused | Media player state |
| Position and duration | Track progress |
| Live BPM and remaining time | `bpm` and `remaining_seconds` attributes |

One receiver processes Open Sound Control (OSC) messages directly from
djay Pro over the local network. It ignores Decks 3 and 4. No deck
selection, MQTT broker or separate bridge is needed. Missing track details
will remain unknown. Playback controls are outside the scope of this project.

## Test on the same Mac as djay Pro

1. Stop any other OSC listener using UDP port `10000` on this Mac.
2. From the repository root, run `python3 scripts/monitor.py --seconds 60`.
3. In djay Pro, open **Settings → Advanced** and send OSC to
   `127.0.0.1` on port `10000`. Load a track while the monitor is running.
4. Check the packet count and deck positions. The monitor reports whether
   title and artist are present without printing their contents.

The monitor binds only to loopback and exits after the requested interval.
Restore your previous OSC destination after testing. When joining mid-track,
some fields may remain unknown until djay sends a change. The receiver
clears each deck after 1.5 seconds without relevant packets for that deck.

## Test in Home Assistant

Use an isolated Home Assistant development instance on a trusted network.
The receiver listens on all IPv4 interfaces and accepts unauthenticated UDP
traffic. Keep the port local to your network and use a single djay sender.

1. Copy [custom_components/djay_osc](custom_components/djay_osc) into the
   instance's configuration directory under `custom_components/djay_osc`.
2. Restart the development instance.
3. Open **Settings → Devices & services → Add integration** and search for
   **djay Pro OSC**.
4. Save the proposed UDP port (`10000`) or choose another port.

5. Point djay Pro at the Home Assistant host and the configured UDP port.
6. Add the two players to a dashboard. Their default entity IDs are
   `media_player.djay_pro_deck_1` and `media_player.djay_pro_deck_2`.

Players update at most once per second. A silent deck becomes unavailable.
When the playback flag is missing, the player estimates playback from
successive positions. Seeking can briefly affect that estimate. Start the
receiver before loading tracks to capture title and artist changes.

Setup retries if the UDP port is busy. For a separate Home Assistant host,
use its LAN address as the OSC destination instead of the Mac's loopback address.

## Development

Clone the repository and run the local checks with Python 3.

```sh
git clone https://github.com/hfanieng/ha-djay-osc.git
cd ha-djay-osc
python3 -m unittest discover -s tests -v
```

These checks cover the repository layout, English strings, Python syntax,
OSC decoding, deck updates and a temporary loopback UDP socket.
The integration test also runs when Home Assistant Core is installed.
To reproduce the local test environment with uv, run

```sh
uv venv --python 3.14
uv pip install homeassistant==2026.12.3
.venv/bin/python -m unittest discover -s tests -v
```

The test uses a temporary configuration and loopback UDP. See
[Contributing](CONTRIBUTING.md) for reporting guidelines.

## References

- [Algoriddim's OSC message reference](https://help.algoriddim.com/user-manual/djay-pro-mac/settings/osc)
- [Home Assistant media player entities](https://developers.home-assistant.io/docs/core/entity/media-player/)
- [HACS integration requirements](https://www.hacs.xyz/docs/publish/integration/)

## License

[MIT](LICENSE) © 2026 Heiko Fanieng.

This independent community project is unaffiliated with Algoriddim and the
Home Assistant project.
