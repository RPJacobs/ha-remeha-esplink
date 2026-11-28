# Remeha ESP-Link for Home Assistant

[Nederlands](README.md) · [Deutsch](README.de.md)

Read a Remeha Calenta 40L directly from Home Assistant over an ESP-Link serial TCP bridge. The integration and bundled dashboard support Dutch, English and German.

## Installation

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg?owner=RPJacobs&repository=ha-remeha-esplink&category=integration)](https://my.home-assistant.io/redirect/hacs_repository/?owner=RPJacobs&repository=ha-remeha-esplink&category=integration)

1. Open **Remeha ESP-Link** with the button, or add this repository to HACS manually as an **Integration**. Install it and restart Home Assistant.
2. Go to **Settings → Devices & services → Add integration → Remeha ESP-Link**. Enter the ESP-Link host and port. The default port is **23**, and the tested serial speed is **9600 baud**.
3. In Home Assistant 2026.5 or newer, go to **Settings → Dashboards → Add dashboard → Community dashboards** and pick **Boiler · Remeha ESP-Link**. Refresh the browser if the option has not appeared yet.

On earlier Home Assistant versions, create a blank dashboard and enter the following in its raw configuration editor:

```yaml
strategy:
  type: custom:remeha-esplink-ketel
```

The dashboard resolves your own entity IDs. It shows a sight glass, live readings, temperatures, diagnostics and parameters. If you have multiple boilers, the strategy uses the first available Remeha ESP-Link entry unless you set `entry_id` in the strategy configuration.

![Boiler overview with a sight glass and live readings](docs/screenshots/ketel-dashboard.jpg)

![Parameter controls in the User and Installer groups](docs/screenshots/ketel-parameters.jpg)

## Parameter controls

In the integration options, choose **User**, **Installer** or **Specialist**. Higher levels include lower levels. Enable writes when Home Assistant is the only application connected to ESP-Link. The dashboard follows this setting. Some parameters, including combustion and safety settings, are read-only. Temperature differences are displayed in °C. A difference of 1 °C equals 1 K.
