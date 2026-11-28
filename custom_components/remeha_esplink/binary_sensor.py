"""Boiler burner and demand signals."""

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity

from .entity import BoilerEntity


async def async_setup_entry(hass, entry, async_add_entities):
    """Add burner, flame and demand signals."""
    async_add_entities(
        [
            BoilerBinarySensor(entry, "burner", "Brander actief", BinarySensorDeviceClass.HEAT),
            BoilerBinarySensor(entry, "flame_detected", "Vlam gedetecteerd"),
            BoilerBinarySensor(entry, "ch_demand", "CV-vraag"),
            BoilerBinarySensor(entry, "dhw_demand", "Warmwatervraag"),
        ]
    )


class BoilerBinarySensor(BoilerEntity, BinarySensorEntity):
    """Boolean status from the boiler controller."""

    def __init__(self, entry, key, name, device_class=None):
        super().__init__(entry, key, name)
        self._attr_device_class = device_class

    @property
    def is_on(self):
        """Return the actual signal, never a decorative flame state."""
        return self.reading
