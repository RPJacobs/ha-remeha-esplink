const strategyType = "remeha-esplink-ketel";
const layoutUrl = new URL("./layout.json", import.meta.url);
const translationsUrl = new URL("./labels.json", import.meta.url);
const numberRow = "remeha-parameter-number";

class ParameterNumberRow extends HTMLElement {
  constructor() {
    super();
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `
      <style>
        :host { display: block; color: var(--primary-text-color); }
        label { display: flex; align-items: center; gap: 12px; min-height: 48px; }
        .name { flex: 1; }
        input { width: 5em; padding: 8px; border: 1px solid var(--divider-color);
          border-radius: 6px; background: var(--card-background-color);
          color: inherit; font: inherit; text-align: end; }
        input::-webkit-inner-spin-button { opacity: 1; }
        .unit { min-width: 2em; }
        [role=alert] { color: var(--error-color); }
      </style>
      <label><span class="name"></span><input type="number"><span class="unit"></span></label>
      <small role="alert"></small>`;
    this.input = root.querySelector("input");
    this.error = root.querySelector("[role=alert]");
    this.revision = 0;
    this.input.addEventListener("input", () => {
      this.editing = true;
      this.revision++;
      this.error.textContent = "";
    });
    this.input.addEventListener("change", () => this.submit());
    this.input.addEventListener("blur", () => {
      if (!Number.isFinite(this.input.valueAsNumber) || !this.input.validity.valid) {
        this.editing = false;
        this.sync();
      }
    });
  }

  setConfig(config) {
    this.config = config;
    this.sync();
  }

  set hass(hass) {
    this.home = hass;
    this.sync();
  }

  sync() {
    if (!this.config || !this.home) return;
    const state = this.home.states[this.config.entity];
    const attrs = state?.attributes ?? {};
    const name = this.config.name ?? attrs.friendly_name ?? this.config.entity;
    this.shadowRoot.querySelector(".name").textContent = name;
    this.shadowRoot.querySelector(".unit").textContent = attrs.unit_of_measurement ?? "";
    this.input.setAttribute("aria-label", name);
    this.input.min = attrs.min ?? "";
    this.input.max = attrs.max ?? "";
    this.input.step = attrs.step ?? "any";
    const available = !!state && Number.isFinite(parseFloat(state.state));
    this.input.disabled = !available || (!this.editing && !!attrs.alleen_uitlezen);
    if (!this.editing) this.input.value = available ? state.state : "";
  }

  async submit() {
    const value = this.input.valueAsNumber;
    if (!Number.isFinite(value) || !this.input.validity.valid || this.input.disabled) return;
    const revision = this.revision;
    try {
      // Returning to the reported value must also supersede a pending write.
      await this.home.callService("number", "set_value", { entity_id: this.config.entity, value });
    } catch (error) {
      if (revision === this.revision) this.error.textContent = error.message ?? String(error);
    } finally {
      if (revision === this.revision) {
        this.editing = false;
        this.sync();
      }
    }
  }
}

if (!customElements.get(numberRow)) customElements.define(numberRow, ParameterNumberRow);

export function localizeLayout(value, language, translation) {
  if (Array.isArray(value)) return value.map((item) => localizeLayout(item, language, translation));
  if (value && typeof value === "object") {
    return Object.fromEntries(
      Object.entries(value).map(([key, item]) => [key, localizeLayout(item, language, translation)])
    );
  }
  if (typeof value !== "string" || !translation) return value;
  const { labels, diagnostics } = translation;
  if (value.includes("Geen actuele meting")) {
    const phrases = JSON.stringify(diagnostics);
    const content = value
      .replace(/\*\*([^*]+)\*\*/g, (_, text) => `**${labels[text] ?? text}**`)
      .replaceAll("Geen actuele meting", labels["Geen actuele meting"])
      .replace(/states\('(@\w+_description)'\) if/g, (_, entity) => {
        const state = `states('${entity}')`;
        return `diagnostics.get(${state}, ${state}) if`;
      });
    return `{% set diagnostics = ${phrases} %}\n${content}`;
  }
  if (value.includes("Hoogste niveau")) {
    const levels = Object.fromEntries(
      ["Gebruiker", "Installateur", "Specialist"].map((level) => [level, labels[level]])
    );
    return value
      .replace("Hoogste niveau", labels["Hoogste niveau"])
      .replace("Wijzig het niveau bij Remeha ESP-Link", labels["Wijzig het niveau bij Remeha ESP-Link"])
      .replace(
        /state_attr\('@parameter_level', 'niveau'\) or 'wordt geladen'/,
        `${JSON.stringify(levels)}.get(state_attr('@parameter_level', 'niveau'), ${JSON.stringify(labels["wordt geladen"])})`
      );
  }
  if (/\/kijkglas-(?:[6-9]|10|11)\.svg$/.test(value)) {
    return value.replace(/\.svg$/, `-${language}.svg`);
  }
  return labels[value] ?? value;
}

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
    if (!value.type && /^@P\d+$/.test(value.entity) && result.entity?.startsWith("number.")) {
      result.type = `custom:${numberRow}`;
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
    const language = (hass.locale?.language ?? hass.language ?? "nl").split("-")[0];
    const [entities, translations] = await Promise.all([
      hass.callWS(request),
      language === "nl"
        ? undefined : fetch(translationsUrl).then((response) => response.ok ? response.json() : undefined),
    ]);
    const translation = translations?.[language] ?? translations?.en;
    if (!Object.keys(entities).length) {
      return localizeLayout({
        title: "Ketel",
        views: [{
          title: "Ketel",
          path: "home",
          cards: [{
            type: "markdown",
            content: "Voeg eerst Remeha ESP-Link toe via Instellingen → Apparaten & diensten.",
          }],
        }],
      }, language, translation);
    }
    const response = await fetch(layoutUrl);
    if (!response.ok) throw new Error("Het Ketel-dashboard kon niet worden geladen.");
    return bindEntities(localizeLayout(await response.json(), translation && (
      translations[language] ? language : "en"
    ), translation), entities);
  }
}

const element = `ll-strategy-dashboard-${strategyType}`;
if (!customElements.get(element)) {
  const browserLanguage = (document.documentElement.lang || navigator.language).split("-")[0];
  const pickerText = {
    nl: ["Ketel", "Kijkglas, live ketelwaarden, diagnose en parameters."],
    en: ["Boiler", "Sight glass, live readings, diagnostics and parameters."],
    de: ["Heizkessel", "Schauglas, Live-Messwerte, Diagnose und Parameter."],
  };
  const [name, description] = pickerText[browserLanguage] ?? pickerText.en;
  customElements.define(element, KetelDashboardStrategy);
  window.customStrategies = window.customStrategies || [];
  window.customStrategies.push({
    type: strategyType,
    strategyType: "dashboard",
    name: `${name} · Remeha ESP-Link`,
    description,
    documentationURL: "https://github.com/RPJacobs/ha-remeha-esplink#keteldashboard",
  });
}
