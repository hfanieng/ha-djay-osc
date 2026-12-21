"""Configure the local OSC port for djay Pro."""

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_PORT
from homeassistant.helpers import config_validation as cv

from .const import DEFAULT_PORT, DOMAIN


class DjayOscConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure one receiver for Deck 1 and Deck 2."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Save the UDP port for the future receiver."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        if user_input is not None:
            return self.async_create_entry(title="djay Pro OSC", data=user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_PORT, default=DEFAULT_PORT): cv.port}),
        )
