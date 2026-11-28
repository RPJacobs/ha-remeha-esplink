"""Common boiler device metadata."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import DOMAIN


class BoilerEntity(CoordinatorEntity):
    """A value from one Calenta boiler."""

    _attr_has_entity_name = True

    def __init__(self, entry, key, name):
        super().__init__(entry.runtime_data)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_name = name
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Remeha Calenta",
            manufacturer="Remeha",
            model="Calenta 40L (ESP-Link)",
        )
        self._key = key

    @property
    def reading(self):
        """Return the latest decoded value."""
        return self.coordinator.data.get(self._key)
