"""Configure a Calenta status connection through ESP-Link."""

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers import config_validation as cv

from . import DOMAIN, POLL_ERRORS
from .protocol import read_status


class RemehaConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure by host and TCP port."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        defaults = {CONF_HOST: "", CONF_PORT: 23}
        if user_input is not None:
            host = user_input[CONF_HOST].strip().lower().rstrip(".")
            port = user_input[CONF_PORT]
            defaults = {CONF_HOST: host, CONF_PORT: port}
            if not host or any(char.isspace() or char in "/@?#" for char in host):
                errors[CONF_HOST] = "invalid_host"
            else:
                await self.async_set_unique_id(f"{host}:{port}")
                self._abort_if_unique_id_configured()
                try:
                    await read_status(host, port)
                except POLL_ERRORS:
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_create_entry(title="Remeha Calenta", data=defaults)

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_HOST, default=defaults[CONF_HOST]): str,
                    vol.Required(CONF_PORT, default=defaults[CONF_PORT]): cv.port,
                }
            ),
            errors=errors,
        )
