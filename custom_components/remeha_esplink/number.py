"""Optional boiler setpoint controls for a dedicated ESP-Link connection."""

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.const import UnitOfTemperature
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import EntityCategory

from . import POLL_ERRORS
from .entity import BoilerEntity
from .parameters import WRITABLE


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([
        BoilerSetpoint(entry, "P1", "Maximale CV-aanvoertemperatuur"),
        BoilerSetpoint(entry, "P2", "Tapwatertemperatuur"),
    ])


class BoilerSetpoint(BoilerEntity, NumberEntity):
    """A boiler user parameter after the installer enables exclusive writes."""

    _attr_device_class = NumberDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_mode = NumberMode.BOX
    _attr_native_step = 1
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, entry, key, name):
        super().__init__(entry, key, name)
        self.offset, self._attr_native_min_value, self._attr_native_max_value = WRITABLE[key]

    @property
    def native_value(self):
        page = self.coordinator.parameter_page
        return None if page is None else page[self.offset]

    @property
    def available(self):
        return (
            super().available and self.coordinator.control_enabled and self.native_value is not None
        )

    async def async_set_native_value(self, value):
        if not self.available or not float(value).is_integer():
            raise HomeAssistantError("Parameter control is unavailable or the value is not a whole number")
        try:
            await self.coordinator.write_user_parameters(
                {self._key: int(value)}, {self._key: self.native_value}
            )
        except POLL_ERRORS + (ValueError,) as error:
            raise HomeAssistantError(str(error)) from error
        finally:
            self.async_write_ha_state()
