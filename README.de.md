# Remeha ESP-Link für Home Assistant (archiviert)

[Nederlands](README.nl.md) · [English](README.md)

> [!IMPORTANT]
> **Dieses Projekt wird nicht mehr gepflegt.** Der Nachfolger [Remeha Gateway](https://github.com/RPJacobs/ha-remeha-gateway) verwendet einen ESP32 mit Tasmota und MQTT. [Installationsanleitung](https://github.com/RPJacobs/ha-remeha-gateway/blob/main/README.de.md) · [Aktuelle Version](https://github.com/RPJacobs/ha-remeha-gateway/releases/latest)
>
> Die Umstellung erfolgt manuell. Sichern Sie Home Assistant, stoppen Sie den ESP-Link-Client und prüfen Sie anschließend die Verweise in Dashboards und Automatisierungen. Die bisherige Dokumentation bleibt unten verfügbar.

Diese Integration liest einen Remeha Calenta 40L über die serielle TCP-Brücke ESP-Link direkt in Home Assistant aus. Die Integration und das mitgelieferte Dashboard unterstützen Niederländisch, Englisch und Deutsch.

## Installation

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg?owner=RPJacobs&repository=ha-remeha-esplink&category=integration)](https://my.home-assistant.io/redirect/hacs_repository/?owner=RPJacobs&repository=ha-remeha-esplink&category=integration)

1. Öffne **Remeha ESP-Link** über die Schaltfläche oder füge dieses Repository manuell in HACS als **Integration** hinzu. Installiere die Integration und starte Home Assistant neu.
2. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen → Remeha ESP-Link**. Gib Host und Port von ESP-Link ein. Der Standardport ist **23**, die getestete Baudrate beträgt **9600 Baud**.
3. Öffne ab Home Assistant 2026.5 **Einstellungen → Dashboards → Dashboard hinzufügen** und wähle unter den Community-Dashboards **Heizkessel · Remeha ESP-Link**. Lade den Browser neu, falls der Eintrag noch fehlt.

Erstelle bei früheren Home-Assistant-Versionen ein leeres Dashboard und füge folgende Zeilen im Editor für die Rohkonfiguration ein:

```yaml
strategy:
  type: custom:remeha-esplink-ketel
```

Das Dashboard ermittelt die Entitäten deiner Installation und zeigt Schauglas, Live-Messwerte, Temperaturen, Diagnosen und Parameter. Bei mehreren Heizkesseln verwendet es den ersten verfügbaren Remeha-ESP-Link-Eintrag, sofern du in der Strategiekonfiguration keine `entry_id` angibst.

![Kesselübersicht mit Schauglas und Live-Messwerten](docs/screenshots/ketel-dashboard.jpg)

![Parameter für Benutzer und Installateure](docs/screenshots/ketel-parameters.jpg)

## ESP-Link-Verbindung ändern

**Einstellungen → Geräte & Dienste → Remeha ESP-Link → ⋮ → Neu konfigurieren**

Gib die neue Adresse und den TCP-Port desselben Kessels ein. Erst nach einer gültigen Statusantwort wird gespeichert. Entitäten, Verlauf und Einstellungen bleiben erhalten.

## Parameter ändern

Wähle in den Integrationsoptionen **Benutzer**, **Installateur** oder **Spezialist**. Höhere Ebenen schließen die niedrigeren ein. Aktiviere Änderungen, wenn ausschließlich Home Assistant die Verbindung zu ESP-Link nutzt. Das Dashboard übernimmt diese Einstellung. Einige Parameter, darunter Verbrennungs- und Sicherheitseinstellungen, sind nur lesbar. Temperaturdifferenzen werden in °C angezeigt. Eine Differenz von 1 °C entspricht 1 K.
