"""Home Assistant setup for Remeha ESP-Link."""

import asyncio
from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .protocol import ProtocolError, read_status

DOMAIN = "remeha_esplink"
PLATFORMS = (Platform.SENSOR, Platform.BINARY_SENSOR)
POLL_ERRORS = (OSError, TimeoutError, asyncio.IncompleteReadError, ProtocolError)
LOGGER = logging.getLogger(__name__)


class BoilerCoordinator(DataUpdateCoordinator):
    """Share a single boiler poll across all entities."""

    async def _async_update_data(self):
        entry = self.config_entry
        try:
            return await read_status(entry.data[CONF_HOST], entry.data[CONF_PORT])
        except POLL_ERRORS as err:
            raise UpdateFailed(f"ESP-Link status read failed: {err}") from err


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Connect and add the sensor platforms."""
    coordinator = BoilerCoordinator(
        hass,
        LOGGER,
        config_entry=entry,
        name=DOMAIN,
        update_interval=timedelta(seconds=10),
        always_update=False,
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload both entity platforms."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
