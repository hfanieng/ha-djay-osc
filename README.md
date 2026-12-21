# djay Pro OSC for Home Assistant

Follow a DJ set from a Home Assistant dashboard. The goal is to show each
[djay Pro](https://www.algoriddim.com/djay) deck as a read-only media player
using Open Sound Control (OSC) over the local network.

> **Early development.** The setup form saves a UDP port. The integration does
> not yet listen for OSC messages or create media players. There is no release
> or HACS listing yet. Keep your current djay Pro destination unchanged.

## Planned dashboard

| Deck information | Home Assistant display |
| --- | --- |
| Track title, artist and album | Now playing |
| Playing or paused | Media player state |
| Position and duration | Track progress |
| Live BPM | Deck attribute |

The integration will receive messages directly from djay Pro for up to four
decks. No MQTT broker or separate bridge is planned. Missing track details
will remain unknown. Playback controls are outside the scope of this project.

## Try the setup form

Use an isolated Home Assistant development instance. This procedure only
tests configuration.

1. Copy [custom_components/djay_osc](custom_components/djay_osc) into the
   instance's configuration directory under `custom_components/djay_osc`.
2. Restart the development instance.
3. Open **Settings → Devices & services → Add integration** and search for
   **djay Pro OSC**.
4. Save the proposed UDP port (`10000`) or choose another port.

The expected result is a single configuration entry with no entities.
Saving the form does not check whether the port is available.

## Development

Clone the repository and run the local checks with Python 3.

```sh
git clone https://github.com/hfanieng/ha-djay-osc.git
cd ha-djay-osc
python3 -m unittest discover -s tests -v
```

These checks cover the repository layout, English strings and Python syntax.
They run without Home Assistant. See [Contributing](CONTRIBUTING.md) for
testing and reporting guidelines.

## References

- [Algoriddim's OSC message reference](https://help.algoriddim.com/user-manual/djay-pro-mac/settings/osc)
- [Home Assistant media player entities](https://developers.home-assistant.io/docs/core/entity/media-player/)
- [HACS integration requirements](https://www.hacs.xyz/docs/publish/integration/)

## License

[MIT](LICENSE) © 2026 Heiko Fanieng.

This independent community project is unaffiliated with Algoriddim and the
Home Assistant project.
