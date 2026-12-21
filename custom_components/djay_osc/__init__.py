"""Home Assistant integration for djay Pro OSC."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .receiver import listen

PLATFORMS = [Platform.MEDIA_PLAYER]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Start the shared IPv4 receiver for this entry."""
    port = entry.data[CONF_PORT]
    try:
        transport, receiver = await listen("0.0.0.0", port)
    except OSError as err:
        raise ConfigEntryNotReady(f"Cannot bind UDP port {port}: {err}") from err
    entry.runtime_data = receiver
    entry.async_on_unload(transport.close)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Let Home Assistant run the registered transport cleanup."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
