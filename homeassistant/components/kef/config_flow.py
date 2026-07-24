"""Config flow for the KEF integration."""

from typing import Any, override

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST
from homeassistant.helpers import aiohttp_client, config_validation as cv

from . import kef_client
from .const import DOMAIN
from .kef_client import KefConnectionError


class KefConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for KEF."""

    VERSION = 1

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the user setup step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST]
            client = kef_client.KefClient(
                host, aiohttp_client.async_get_clientsession(self.hass)
            )
            try:
                device_info = await client.get_device_info()
            except KefConnectionError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(device_info.mac_address)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=device_info.speaker_name,
                    data={
                        CONF_HOST: host,
                        "model": device_info.speaker_model,
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_HOST): cv.string}),
            errors=errors,
        )
