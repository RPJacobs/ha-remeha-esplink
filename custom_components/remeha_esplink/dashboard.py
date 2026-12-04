"""Expose the optional Ketel dashboard strategy to Home Assistant."""

from pathlib import Path

import voluptuous as vol

from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components import websocket_api
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

URL_BASE = "/remeha_esplink/dashboard"


async def async_register_dashboard(hass: HomeAssistant) -> None:
    """Register the bundled dashboard and its registry lookup once."""
    assets = Path(__file__).parent / "dashboard_assets"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(URL_BASE, str(assets), False)]
    )
    websocket_api.async_register_command(hass, websocket_dashboard_entities)
    add_extra_js_url(hass, f"{URL_BASE}/strategy.js?v=1.0.2")


@websocket_api.websocket_command(
    {
        vol.Required("type"): "remeha_esplink/dashboard/entities",
        vol.Optional("entry_id"): str,
    }
)
@callback
def websocket_dashboard_entities(hass, connection, msg):
    """Resolve the current installation's entity IDs for a boiler."""
    registry = er.async_get(hass)
    for config in hass.config_entries.async_entries("remeha_esplink"):
        if msg.get("entry_id", config.entry_id) != config.entry_id:
            continue
        prefix = f"{config.entry_id}_"
        entities = {
            item.unique_id.removeprefix(prefix): item.entity_id
            for item in er.async_entries_for_config_entry(registry, config.entry_id)
            if item.platform == "remeha_esplink"
            and item.unique_id.startswith(prefix)
            and not item.disabled
            and connection.user.permissions.check_entity(item.entity_id, POLICY_READ)
        }
        if entities:
            connection.send_result(msg["id"], entities)
            return
    connection.send_result(msg["id"], {})
