const strategyType = "remeha-esplink-ketel";
const layoutUrl = new URL("./layout.json", import.meta.url);

export function bindEntities(value, entities) {
  if (Array.isArray(value)) {
    return value.map((item) => bindEntities(item, entities)).filter((item) => item !== undefined);
  }
  if (value && typeof value === "object") {
    const result = {};
    for (const [key, item] of Object.entries(value)) {
      const resolved = bindEntities(item, entities);
      if (resolved === undefined) return undefined;
      if (["entities", "visibility", "conditions"].includes(key) && !resolved.length) {
        return undefined;
      }
      result[key] = resolved;
    }
    return result;
  }
  if (typeof value !== "string") return value;
  if (/^@\w+$/.test(value)) return entities[value.slice(1)];
  return value.replace(/@(\w+)/g, (_, key) => entities[key] ?? "sensor.remeha_esplink_missing");
}

class KetelDashboardStrategy extends HTMLElement {
  static async generate(config, hass) {
    const request = { type: "remeha_esplink/dashboard/entities" };
    if (config.entry_id) request.entry_id = config.entry_id;
    const entities = await hass.callWS(request);
    if (!Object.keys(entities).length) {
      return {
        title: "Ketel",
        views: [{
          title: "Ketel",
          path: "home",
          cards: [{
            type: "markdown",
            content: "Voeg eerst Remeha ESP-Link toe via Instellingen → Apparaten & diensten.",
          }],
        }],
      };
    }
    const response = await fetch(layoutUrl);
    if (!response.ok) throw new Error("Het Ketel-dashboard kon niet worden geladen.");
    return bindEntities(await response.json(), entities);
  }
}

const element = `ll-strategy-dashboard-${strategyType}`;
if (!customElements.get(element)) {
  customElements.define(element, KetelDashboardStrategy);
  window.customStrategies = window.customStrategies || [];
  window.customStrategies.push({
    type: strategyType,
    strategyType: "dashboard",
    name: "Ketel · Remeha ESP-Link",
    description: "Kijkglas, live ketelwaarden, diagnose en parameters.",
    documentationURL: "https://github.com/RPJacobs/ha-remeha-esplink#keteldashboard",
  });
}
