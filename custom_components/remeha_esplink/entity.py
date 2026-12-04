"""Common boiler device metadata."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import DOMAIN, POLL_ERRORS
from .parameter_catalog import LEVELS, PARAMETERS


class BoilerEntity(CoordinatorEntity):
    """A value from one Calenta boiler."""

    _attr_has_entity_name = True

    def __init__(self, entry, key, name):
        super().__init__(entry.runtime_data)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key.lower()
        self._fallback_name = name
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Remeha Calenta",
            manufacturer="Remeha",
            model="Calenta 40L (ESP-Link)",
        )
        self._key = key

    @property
    def name(self):
        """Use the configured Home Assistant language, with a Dutch fallback."""
        return super().name or self._fallback_name

    @property
    def reading(self):
        """Return the latest decoded value."""
        return self.coordinator.data.get(self._key)


class BoilerParameter(BoilerEntity):
    """A named setting on a validated parameter page."""

    def __init__(self, entry, key):
        self.parameter = PARAMETERS[key]
        name = self.parameter.name if key in {"P1", "P2"} else f"{key} · {self.parameter.name}"
        super().__init__(entry, key, name)

    @property
    def raw_parameter(self):
        page = (
            self.coordinator.extended_parameter_page
            if self.parameter.page else self.coordinator.parameter_page
        )
        return self.parameter.raw(page)

    @property
    def available(self):
        return (
            super().available
            and self.parameter.level <= self.coordinator.parameter_level
            and self.raw_parameter is not None
        )

    @property
    def extra_state_attributes(self):
        return {
            "parameter": self._key,
            "niveau": LEVELS[self.parameter.level - 1],
            "alleen_uitlezen": not self.parameter.write or not self.coordinator.control_enabled,
        }

    async def async_set_parameter(self, raw):
        # The coordinator checks write permission under the shared serial lock.
        # While another parameter is being written, its journal is temporarily set.
        if not self.available:
            raise HomeAssistantError("Deze ketelparameter kan nu alleen worden uitgelezen")
        try:
            await self.coordinator.write_parameters({self._key: raw}, {self._key: self.raw_parameter})
        except POLL_ERRORS + (ValueError,) as error:
            raise HomeAssistantError(str(error)) from error
        finally:
            self.async_write_ha_state()
