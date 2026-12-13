# Remeha ESP-Link for Home Assistant (archived)

**English** · [Nederlands](README.nl.md) · [Deutsch](README.de.md)

> [!IMPORTANT]
> **This project is no longer maintained.** Continue with [Remeha Gateway](https://github.com/RPJacobs/ha-remeha-gateway), the successor for ESP32 with Tasmota and MQTT. [Installation guide](https://github.com/RPJacobs/ha-remeha-gateway#1-prepare-the-esp32) · [Latest release](https://github.com/RPJacobs/ha-remeha-gateway/releases/latest)
>
> Migration is manual. Back up Home Assistant, stop the ESP-Link client and check your dashboard and automation references after switching. The original documentation remains below for existing installations.

Monitor a Remeha Calenta 40L locally through the ESP-Link serial-to-TCP bridge. This HACS integration includes an optional dashboard and supports English, Dutch and German.

## Installation

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg?owner=RPJacobs&repository=ha-remeha-esplink&category=integration)](https://my.home-assistant.io/redirect/hacs_repository/?owner=RPJacobs&repository=ha-remeha-esplink&category=integration)

1. Open **Remeha ESP-Link** using the button above, or add this repository to HACS as a custom repository in the **Integration** category.
2. Download **Remeha ESP-Link** and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration → Remeha ESP-Link**.
4. Enter the ESP-Link IP address or hostname. The default TCP port is **23**. The tested serial speed is **9600 baud**.

One status request every ten seconds updates all entities. The integration checks the frame length, address, type and CRC. Readings include flow and return temperatures, pressure, pump and fan operation, burner activity, heat demand, cylinder temperature, setpoints and diagnostic codes. Missing temperature sensors return no numeric value.

ESP-Link can mix traffic from multiple clients. Use a single application to poll the boiler and restrict TCP port 23 to trusted clients on your local network.

## Change ESP-Link connection

**Settings → Devices & services → Remeha ESP-Link → ⋮ → Reconfigure**

Enter the new address and TCP port of the same boiler. A valid status response is required before saving. Entities, history and options are preserved.

## Boiler dashboard

In Home Assistant 2026.5 or later, select **Settings → Dashboards → Add dashboard**. Under community dashboards, choose **Boiler · Remeha ESP-Link**. The name may start with **Ketel** or **Heizkessel** depending on your language. Refresh the browser after installation or an update.

The sight glass, chart, diagnostics and parameter controls use your own boiler entities. Temperature differences appear in °C. A difference of 1 °C equals 1 K.

![Boiler dashboard showing flow, return and burner status](docs/screenshots/ketel-dashboard.jpg)

![User and installer parameters](docs/screenshots/ketel-parameters.jpg)

You can also create an empty dashboard and paste the following into the raw configuration editor. Use this method for versions before 2026.5.

```yaml
strategy:
  type: custom:remeha-esplink-ketel
```

With multiple boilers, the dashboard defaults to the first available Remeha ESP-Link entry. To select a specific boiler, add `entry_id` under `strategy`. Copy the ID from **Settings → Devices & services → Remeha ESP-Link → ⋮ → Copy entry ID** for the relevant entry.

## Parameter access

Under **Settings → Devices & services → Remeha ESP-Link → Configure**, choose the highest level you need. Lower levels remain visible. Existing installations start at **User**. Enable **Allow changes** only when Home Assistant is the sole application communicating with ESP-Link.

| Level | Editable parameters |
| --- | --- |
| User | P1–P8. P2 accepts 60–65 °C. Existing lower values remain visible. |
| Installer | P23, P25–P29, P32–P33 and P40. Minimum heating pump speed cannot exceed maximum speed. |
| Specialist | P73–P76 and P94 after validation of the second parameter page. Minimum waiting time cannot exceed maximum waiting time. |

Safety controls, combustion settings and revision-specific parameters are read-only. Access limits also apply to Home Assistant service calls. Names and user ranges follow the [Calenta 40L installation and service manual (Dutch)](https://documentation.remeha.nl/wp-content/uploads/sites/68/2025/12/Installatie-en-servicehandleiding-Calenta-40L-NL-V10.pdf).

During a write, Home Assistant pauses its polling and checks the entire parameter page before and after the change. On failure it tries to restore the original page. If it cannot confirm restoration or exit from service mode, it blocks further writes across restarts. Inspect the boiler on site before enabling writes again.

You can continue using your own dashboard.
