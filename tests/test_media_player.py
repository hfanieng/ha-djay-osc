"""Exercise the actual HA config flow, entities and UDP lifecycle on loopback."""

import asyncio
from importlib.util import find_spec
from pathlib import Path
import shutil
import socket
import tempfile
import unittest
from unittest.mock import patch

from test_receiver import bundle, message


@unittest.skipUnless(find_spec("homeassistant"), "Requires Home Assistant Core")
class PlayerTests(unittest.TestCase):
    def test_local_home_assistant(self):
        asyncio.run(self._run())

    async def _run(self):
        from homeassistant import bootstrap, loader
        from homeassistant.config_entries import SOURCE_USER
        from homeassistant.core import HomeAssistant

        with tempfile.TemporaryDirectory() as path:
            shutil.copytree("custom_components", Path(path) / "custom_components")
            hass = HomeAssistant(path)
            loader.async_setup(hass)
            hass.config.skip_pip = True
            try:
                config = {
                    "homeassistant": {
                        "time_zone": "UTC", "latitude": 0, "longitude": 0,
                        "elevation": 0, "unit_system": "metric",
                    },
                    "http": {"server_host": ["127.0.0.1"]},
                }
                self.assertIsNotNone(await bootstrap.async_from_config_dict(config, hass))
                await self._exercise(hass, SOURCE_USER)
            finally:
                await hass.async_stop(force=True)

    async def _exercise(self, hass, source):
        from homeassistant.helpers import device_registry as dr, entity_registry as er

        from custom_components.djay_osc.receiver import listen

        async def loopback(host, port):
            return await listen("127.0.0.1", port)

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.bind(("127.0.0.1", 0))
            address = probe.getsockname()
        with patch("custom_components.djay_osc.listen", loopback):
            result = await hass.config_entries.flow.async_init(
                "djay_osc", context={"source": source}, data={"port": address[1]}
            )
            await hass.async_block_till_done()
        entry = result["result"]
        ids = [f"media_player.djay_pro_deck_{n}" for n in (1, 2)]
        self.assertCountEqual(hass.states.async_entity_ids("media_player"), ids)
        service, = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
        self.assertEqual(service.entry_type, dr.DeviceEntryType.SERVICE)
        self.assertEqual(service.name, "djay Pro")
        self.assertEqual(service.manufacturer, "Algoriddim")
        registry = er.async_get(hass)
        for number, entity_id in enumerate(ids, 1):
            entity = registry.async_get(entity_id)
            self.assertEqual(entity.unique_id, f"{entry.entry_id}_deck_{number}")
            self.assertEqual(entity.device_id, service.id)

        def states():
            return [hass.states.get(key).state for key in ids]

        self.assertEqual(states(), ["unavailable", "unavailable"])
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
            sender.sendto(bundle(
                message(1, "song/title", "Demo", "s"),
                message(1, "song/artist", "Example", "s"),
                message(1, "song/duration", 100),
                message(1, "playback/time", 10),
                message(1, "playback/bpm", 125),
                message(1, "playback/playing", 1),
                message(2, "playback/playing", 0),
            ), address)
            await asyncio.sleep(1.1)
            self.assertEqual(states(), ["playing", "paused"])
            attrs = hass.states.get(ids[0]).attributes
            self.assertEqual(attrs["media_title"], "Demo")
            self.assertEqual(attrs["media_artist"], "Example")
            self.assertEqual(attrs["remaining_seconds"], 90)
            self.assertEqual(attrs["bpm"], 125)
            self.assertEqual(attrs["supported_features"], 0)
            sender.sendto(message(2, "song/loaded", 0), address)
            await asyncio.sleep(1)
            self.assertEqual(states(), ["unavailable", "idle"])
            self.assertNotIn("media_title", hass.states.get(ids[0]).attributes)
        self.assertTrue(await hass.config_entries.async_unload(entry.entry_id))
        await asyncio.sleep(0)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.bind(address)
