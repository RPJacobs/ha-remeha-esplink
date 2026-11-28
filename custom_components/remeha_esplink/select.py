"""Named choices for Calenta user settings."""

from homeassistant.components.select import SelectEntity
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import EntityCategory

from .entity import BoilerParameter
from .parameter_catalog import PARAMETERS


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(
        BoilerChoice(entry, key)
        for key, parameter in PARAMETERS.items()
        if parameter.write and parameter.choices and parameter.level <= entry.runtime_data.parameter_level
    )


class BoilerChoice(BoilerParameter, SelectEntity):
    """A user setting with named choices in place of numeric codes."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, entry, key):
        super().__init__(entry, key)
        self._attr_options = list(self.parameter.choices)

    @property
    def current_option(self):
        option = self.parameter.display(self.raw_parameter)
        return option if option in self.options else None

    async def async_select_option(self, option):
        if option not in self.options:
            raise HomeAssistantError("Deze keuze bestaat niet voor de ketelparameter")
        await self.async_set_parameter(self.options.index(option))
