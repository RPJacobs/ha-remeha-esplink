"""Temperature, circulation and operating sensors."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE, UnitOfPressure, UnitOfTemperature
from homeassistant.helpers.entity import EntityCategory

from .diagnostics import describe_diagnostic
from .entity import BoilerEntity, BoilerParameter
from .parameter_catalog import LEVELS, PARAMETERS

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
    "status_code": ("Statuscode", "Ketelbedrijf", "mdi:fire"),
    "substatus_code": ("Substatuscode", "Bedrijfsfase", "mdi:list-status"),
    "blocking_code": ("Blokkeringscode", "Tijdelijke blokkering", "mdi:alert-outline"),
    "lockout_code": ("Vergrendelingscode", "Vergrendeling", "mdi:lock-alert-outline"),
    "three_way_valve": ("Driewegklep", "Stand driewegklep", "mdi:valve"),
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
        BoilerDiagnostic(entry, key, name)
        for key, (name, _, _) in DIAGNOSTICS.items()
    )
    entities.extend(
        BoilerDiagnostic(entry, key, name, icon=icon)
        for key, (_, name, icon) in DIAGNOSTICS.items()
    )
    entities.append(BoilerParameterLevel(entry, "parameter_level", "Parameterniveau"))
    entities.extend(
        BoilerParameterReading(entry, key)
        for key, parameter in PARAMETERS.items()
        if not parameter.write and parameter.level <= entry.runtime_data.parameter_level
    )
    async_add_entities(entities)


class BoilerSensor(BoilerEntity, SensorEntity):
    """One measurement."""

    def __init__(self, entry, key, name, unit, device_class):
        super().__init__(entry, key, name)
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class
        if unit:
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self):
        """Return the reading with its native unit."""
        return self.reading


class BoilerDiagnostic(BoilerEntity, SensorEntity):
    """Expose a raw code or its Dutch explanation on the boiler device."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, entry, key, name, *, icon=None):
        self._show_description = icon is not None
        unique_key = f"{key}_description" if self._show_description else key
        super().__init__(entry, unique_key, name)
        self._diagnostic_key = key
        self._attr_icon = icon
        self._attr_entity_registry_visible_default = self._show_description

    @property
    def _code(self):
        return self.coordinator.data.get(self._diagnostic_key)

    @property
    def _description(self):
        data = self.coordinator.data
        return describe_diagnostic(
            self._diagnostic_key, self._code, data.get("status_code"), data.get("blocking_code")
        )

    @property
    def native_value(self):
        return self._description if self._show_description else self._code

    @property
    def extra_state_attributes(self):
        if self._show_description:
            return {"code": self._code}
        return {"omschrijving": self._description}


class BoilerParameterReading(BoilerParameter, SensorEntity):
    """A read-only configuration value."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, entry, key):
        super().__init__(entry, key)
        self._attr_native_unit_of_measurement = self.parameter.unit

    @property
    def native_value(self):
        return self.parameter.display(self.raw_parameter)


class BoilerParameterLevel(BoilerEntity, SensorEntity):
    """Expose the selected level to dashboard conditions."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        return self.coordinator.parameter_level

    @property
    def extra_state_attributes(self):
        return {"niveau": LEVELS[self.native_value - 1]}
