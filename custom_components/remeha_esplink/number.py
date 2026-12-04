"""Numeric settings on the Calenta 40L."""

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import EntityCategory

from .entity import BoilerParameter
from .parameter_catalog import PARAMETERS
from .parameters import NumberWriteBuffer


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(
        BoilerNumber(entry, key)
        for key, parameter in PARAMETERS.items()
        if parameter.write and parameter.limits and parameter.level <= entry.runtime_data.parameter_level
    )


class BoilerNumber(BoilerParameter, NumberEntity):
    """A setting with numeric limits and a defined hardware step."""

    _attr_mode = NumberMode.BOX
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, entry, key):
        super().__init__(entry, key)
        self._attr_native_unit_of_measurement = self.parameter.unit
        if self.parameter.unit == "°C" and key in {"P1", "P2", "P23", "P25", "P26", "P27"}:
            self._attr_device_class = NumberDeviceClass.TEMPERATURE
        low, high = self.parameter.limits
        self._attr_native_min_value = self.parameter.display(low)
        self._attr_native_max_value = self.parameter.display(high)
        self._attr_native_step = self.parameter.scale

    @property
    def native_value(self):
        return self.parameter.display(self.raw_parameter)

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self._writes = NumberWriteBuffer(self.async_set_parameter, self.hass.async_create_task)
        self.async_on_remove(self._writes.cancel_pending)

    async def async_set_native_value(self, value):
        raw = value / self.parameter.scale
        if not raw.is_integer():
            raise HomeAssistantError("Gebruik de stapgrootte van deze ketelparameter")
        await self._writes.set_value(int(raw))
