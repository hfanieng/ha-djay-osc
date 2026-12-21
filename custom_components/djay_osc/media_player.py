"""Read-only djay Pro Automix decks."""

from datetime import datetime, timedelta

from homeassistant.components.media_player import (
    MediaPlayerEntity,
    MediaPlayerState,
    MediaType,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .receiver import Deck


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Expose both decks through the existing receiver."""
    service = DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        entry_type=DeviceEntryType.SERVICE,
        name="djay Pro",
        manufacturer="Algoriddim",
    )
    async_add_entities(DjayDeck(entry, number, service) for number in (1, 2))


class DjayDeck(MediaPlayerEntity):
    """Sample the latest deck snapshot once per second."""

    _attr_should_poll = False
    _attr_media_content_type = MediaType.MUSIC

    def __init__(self, entry: ConfigEntry, number: int, service: DeviceInfo) -> None:
        self._attr_device_info = service
        self._attr_unique_id = f"{entry.entry_id}_deck_{number}"
        self._attr_name = f"djay Pro Deck {number}"
        self._receiver = entry.runtime_data
        self._number = number
        self._previous: Deck | None = None
        self._attr_available = False

    async def async_added_to_hass(self) -> None:
        """Stop sampling automatically when the entity is removed."""
        self.async_on_remove(
            async_track_time_interval(self.hass, self._refresh, timedelta(seconds=1))
        )
        self._refresh(dt_util.utcnow())

    @callback
    def _refresh(self, now: datetime) -> None:
        current = self._receiver.decks.get(self._number)
        previous = self._previous
        self._previous = current
        self._attr_available = current is not None
        deck = current or Deck()
        playing = deck.playing
        # Joining mid-track can miss the initial playing flag.
        if (
            playing is None
            and previous is not None
            and previous.position is not None
            and deck.position is not None
        ):
            delta = deck.position - previous.position
            if 0 < delta < 2:
                playing = True
            elif delta == 0 and deck.position > 0:
                playing = False

        if deck.loaded is False or (playing is None and deck.position == 0):
            state = MediaPlayerState.IDLE
        elif playing is not None:
            state = MediaPlayerState.PLAYING if playing else MediaPlayerState.PAUSED
        else:
            state = None
        if current == previous and state == self.state:
            return

        self._attr_state = state
        self._attr_media_title = deck.title
        self._attr_media_artist = deck.artist
        self._attr_media_duration = deck.duration
        self._attr_media_position = deck.position
        self._attr_media_position_updated_at = now if deck.position is not None else None
        self._attr_extra_state_attributes = {
            "bpm": deck.bpm,
            "remaining_seconds": round(deck.remaining) if deck.remaining is not None else None,
        }
        self.async_write_ha_state()
