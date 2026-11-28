"""Home Assistant setup for Remeha ESP-Link."""

import asyncio
from datetime import timedelta
import logging
from time import monotonic

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .parameters import ParameterPort, WriteError, validate_changes
from .protocol import ProtocolError, read_status

DOMAIN = "remeha_esplink"
PLATFORMS = (Platform.SENSOR, Platform.BINARY_SENSOR, Platform.NUMBER)
CONTROL_ENABLED = "enable_parameter_writes"
POLL_ERRORS = (OSError, TimeoutError, asyncio.IncompleteReadError, ProtocolError)
LOGGER = logging.getLogger(__name__)


class BoilerCoordinator(DataUpdateCoordinator):
    """Share a single boiler poll across all entities."""

    async def _async_setup(self):
        self.serial_lock = asyncio.Lock()
        entry = self.config_entry
        self.parameter_port = ParameterPort(entry.data[CONF_HOST], entry.data[CONF_PORT])
        self.journal = Store(self.hass, 1, f"{DOMAIN}.{entry.entry_id}.transaction", private=True)
        self.write_uncertain = bool(await self.journal.async_load())
        self.parameter_page = None
        self.parameter_read_at = 0.0

    async def _async_update_data(self):
        entry = self.config_entry
        try:
            async with self.serial_lock:
                status = await read_status(entry.data[CONF_HOST], entry.data[CONF_PORT])
                if self.control_enabled and monotonic() - self.parameter_read_at >= 60:
                    try:
                        self.parameter_page = await self.parameter_port.read_page()
                        self.parameter_read_at = monotonic()
                    except POLL_ERRORS:
                        LOGGER.debug("Could not read Remeha user parameters", exc_info=True)
                return status
        except POLL_ERRORS as err:
            raise UpdateFailed(f"ESP-Link status read failed: {err}") from err

    @property
    def control_enabled(self):
        return bool(self.config_entry.options.get(CONTROL_ENABLED)) and not self.write_uncertain

    async def write_user_parameters(self, changes, expected):
        validate_changes(changes)
        if not isinstance(expected, dict) or any(type(expected.get(key)) is not int for key in changes):
            raise ValueError("Provide the old value of each changed parameter")
        async with self.serial_lock:
            if not self.control_enabled:
                raise WriteError("Parameter writes are disabled")
            await self.journal.async_save({"in_progress": True})
            self.write_uncertain = True
            try:
                self.parameter_page = await self.parameter_port.change(changes, expected)
            except POLL_ERRORS as error:
                if not isinstance(error, WriteError) or not error.uncertain:
                    await self.journal.async_remove()
                    self.write_uncertain = False
                raise
            else:
                await self.journal.async_remove()
                self.write_uncertain = False
                return self.parameter_page


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Connect and add the sensor platforms."""
    coordinator = BoilerCoordinator(
        hass,
        LOGGER,
        config_entry=entry,
        name=DOMAIN,
        update_interval=timedelta(seconds=10),
        always_update=True,
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload both entity platforms."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
