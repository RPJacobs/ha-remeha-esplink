"""Home Assistant setup for Remeha ESP-Link."""

import asyncio
from datetime import timedelta
import logging
from time import monotonic

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .parameter_catalog import PARAMETERS, SPECIALIST, parameter_level
from .parameters import BLOCKS_PER_PAGE, FIRST_BLOCK, ParameterPort, WriteError, validate_changes
from .protocol import ProtocolError, read_status

DOMAIN = "remeha_esplink"
PLATFORMS = (Platform.SENSOR, Platform.BINARY_SENSOR, Platform.NUMBER, Platform.SELECT)
CONTROL_ENABLED = "enable_parameter_writes"
POLL_ERRORS = (OSError, TimeoutError, asyncio.IncompleteReadError, ProtocolError)
LOGGER = logging.getLogger(__name__)


class BoilerCoordinator(DataUpdateCoordinator):
    """Share a single boiler poll across all entities."""

    async def _async_setup(self):
        self.serial_lock = asyncio.Lock()
        self.unloading = False
        entry = self.config_entry
        self.parameter_port = ParameterPort(entry.data[CONF_HOST], entry.data[CONF_PORT])
        self.journal = Store(self.hass, 1, f"{DOMAIN}.{entry.entry_id}.transaction", private=True)
        self.write_uncertain = bool(await self.journal.async_load())
        self.parameter_page = None
        self.extended_parameter_page = None
        self.parameter_read_at = float("-inf")

    async def _async_update_data(self):
        entry = self.config_entry
        try:
            async with self.serial_lock:
                status = await read_status(entry.data[CONF_HOST], entry.data[CONF_PORT])
                if monotonic() - self.parameter_read_at >= 60:
                    self.parameter_read_at = monotonic()
                    try:
                        self.parameter_page = await self.parameter_port.read_page()
                    except POLL_ERRORS:
                        self.parameter_page = None
                        LOGGER.debug("Could not read the first Remeha parameter page", exc_info=True)
                    if self.parameter_level >= SPECIALIST and self.parameter_page is not None:
                        try:
                            self.extended_parameter_page = await self.parameter_port.read_page(
                                FIRST_BLOCK + BLOCKS_PER_PAGE
                            )
                        except POLL_ERRORS:
                            self.extended_parameter_page = None
                            LOGGER.debug("Could not verify the second Remeha parameter page", exc_info=True)
                    else:
                        self.extended_parameter_page = None
                return status
        except POLL_ERRORS as err:
            raise UpdateFailed(f"ESP-Link status read failed: {err}") from err

    @property
    def control_enabled(self):
        return (
            bool(self.config_entry.options.get(CONTROL_ENABLED))
            and not self.write_uncertain
            and not self.unloading
        )

    @property
    def parameter_level(self):
        return parameter_level(self.config_entry.options)

    async def write_parameters(self, changes, expected):
        validate_changes(changes, self.parameter_level)
        if not isinstance(expected, dict) or any(type(expected.get(key)) is not int for key in changes):
            raise ValueError("Provide the old value of each changed parameter")
        async with self.serial_lock:
            level = self.parameter_level
            validate_changes(changes, level)
            if not self.control_enabled:
                raise WriteError("Parameter writes are disabled")
            await self.journal.async_save({"in_progress": True})
            self.write_uncertain = True
            try:
                self.parameter_page = await self.parameter_port.change(changes, expected, level)
            except POLL_ERRORS as error:
                if not isinstance(error, WriteError) or not error.uncertain:
                    await self.journal.async_remove()
                    self.write_uncertain = False
                raise
            else:
                await self.journal.async_remove()
                self.write_uncertain = False
                self.async_update_listeners()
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


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Clear the old Diagnostic category even for inactive parameter sensors."""
    if entry.version != 1:
        return False
    if entry.minor_version < 2:
        parameter_ids = {f"{entry.entry_id}_{key}" for key in (*PARAMETERS, "parameter_level")}
        registry = er.async_get(hass)
        for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
            if (
                entity.domain == Platform.SENSOR
                and entity.unique_id in parameter_ids
                and entity.entity_category == EntityCategory.DIAGNOSTIC
            ):
                registry.async_update_entity(entity.entity_id, entity_category=None)
        hass.config_entries.async_update_entry(entry, minor_version=2)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Finish an in-flight transaction before reloading the options."""
    coordinator = entry.runtime_data
    async with coordinator.serial_lock:
        coordinator.unloading = True
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if not unloaded:
        coordinator.unloading = False
    return unloaded
