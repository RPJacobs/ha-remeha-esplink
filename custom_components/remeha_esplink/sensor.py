"""Temperature, circulation and operating sensors."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE, UnitOfPressure, UnitOfTemperature
from homeassistant.helpers.entity import EntityCategory

from .entity import BoilerEntity

TEMPERATURES = {
    "flow_temperature": "Aanvoertemperatuur",
    "return_temperature": "Retourtemperatuur",
    "dhw_inlet_temperature": "Koudwaterinlaat",
    "outdoor_temperature": "Buitentemperatuur",
    "cylinder_temperature": "Boilervattemperatuur",
    "boiler_temperature": "Keteltemperatuur",
    "room_temperature": "Ruimtetemperatuur",
    "ch_setpoint": "CV-setpoint",
    "dhw_setpoint": "Warmwater-setpoint",
    "room_setpoint": "Ruimte-setpoint",
    "internal_setpoint": "Intern setpoint",
    "control_temperature": "Ketelregeling temperatuur",
    "solar_temperature": "Zonnecollectortemperatuur",
}

NUMERIC = {
    "temperature_difference": ("Temperatuurverschil", "K", None),
    "pressure": ("Waterdruk", UnitOfPressure.BAR, SensorDeviceClass.PRESSURE),
    "pump_speed": ("Pompsnelheid", PERCENTAGE, None),
    "fan_speed": ("Ventilatortoerental", "rpm", None),
    "fan_setpoint": ("Ventilator-setpoint", "rpm", None),
    "burner_power": ("Brandervermogen", PERCENTAGE, None),
    "available_power": ("Beschikbaar vermogen", PERCENTAGE, None),
    "ionisation_current": ("Ionisatiestroom", "µA", None),
    "dhw_flow_rate": ("Warmwaterdebiet", "L/min", SensorDeviceClass.VOLUME_FLOW_RATE),
}

DIAGNOSTICS = {
    "status_code": "Statuscode",
    "substatus_code": "Substatuscode",
    "blocking_code": "Blokkeringscode",
    "lockout_code": "Vergrendelingscode",
    "three_way_valve": "Driewegklep",
}


async def async_setup_entry(hass, entry, async_add_entities):
    """Add all decoded status sensors."""
    entities = [
        BoilerSensor(entry, key, name, UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE)
        for key, name in TEMPERATURES.items()
    ]
    entities.extend(
        BoilerSensor(entry, key, name, unit, device_class)
        for key, (name, unit, device_class) in NUMERIC.items()
    )
    entities.extend(
        BoilerSensor(entry, key, name, diagnostic=True)
        for key, name in DIAGNOSTICS.items()
    )
    async_add_entities(entities)


class BoilerSensor(BoilerEntity, SensorEntity):
    """One measurement or diagnostic code."""

    def __init__(self, entry, key, name, unit=None, device_class=None, *, diagnostic=False):
        super().__init__(entry, key, name)
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class
        if unit:
            self._attr_state_class = SensorStateClass.MEASUREMENT
        if diagnostic:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        """Return the reading with its native unit."""
        return self.reading
