# Remeha ESP-Link voor Home Assistant (gearchiveerd)

[English](README.md) · [Deutsch](README.de.md)

> [!IMPORTANT]
> **Dit project wordt niet meer onderhouden.** Stap over op [Remeha Gateway](https://github.com/RPJacobs/ha-remeha-gateway), de opvolger voor ESP32 met Tasmota en MQTT. [Installatiehandleiding](https://github.com/RPJacobs/ha-remeha-gateway/blob/main/README.nl.md) · [Nieuwste versie](https://github.com/RPJacobs/ha-remeha-gateway/releases/latest)
>
> Overstappen gaat handmatig. Maak een back-up van Home Assistant, stop de ESP-Link-client en controleer na de overstap je dashboards en automatiseringen. Hieronder staat de oorspronkelijke documentatie voor bestaande installaties.

Een lokale HACS-integratie voor de Remeha Calenta 40L. Home Assistant leest de ketel rechtstreeks uit via de seriële TCP-brug van ESP-Link. De integratie bevat een optioneel dashboard en ondersteunt Nederlands, Engels en Duits.

## Installeren

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg?owner=RPJacobs&repository=ha-remeha-esplink&category=integration)](https://my.home-assistant.io/redirect/hacs_repository/?owner=RPJacobs&repository=ha-remeha-esplink&category=integration)

1. Open **Remeha ESP-Link** via de knop. Je kunt dit project ook handmatig als **aangepaste repository** aan HACS toevoegen met categorie **Integratie**.
2. Download **Remeha ESP-Link** en herstart Home Assistant.
3. Kies **Instellingen → Apparaten & diensten → Integratie toevoegen → Remeha ESP-Link**.
4. Vul het IP-adres of de hostnaam in van je ESP-Link-module. De standaardpoort is **23**. De geteste seriële instelling is **9600 baud**.

De integratie verzamelt onder meer aanvoer, retour, druk, pomp, ventilator, branderactiviteit, warmtevraag, boilervattemperatuur, setpoints en diagnosecodes. Een ontbrekende temperatuursensor levert geen numerieke waarde op. Er volgt elke tien seconden één statusaanvraag voor alle entiteiten. Statusframes worden op lengte, adres, type en CRC gecontroleerd.

De ESP-Link-brug kan verkeer van verschillende clients mengen. Gebruik tijdens normaal bedrijf bij voorkeur één toepassing die de ketel actief peilt. Laat TCP-poort 23 uitsluitend bereikbaar op het lokale netwerk voor vertrouwde clients.

## ESP-Link-verbinding wijzigen

**Instellingen → Apparaten & diensten → Remeha ESP-Link → ⋮ → Opnieuw configureren**

Vul het nieuwe adres en de TCP-poort van dezelfde ketel in. De wijziging wordt pas opgeslagen na een geldig statusantwoord. Entiteiten, historie en instellingen blijven behouden.

## Keteldashboard

Open in Home Assistant 2026.5 of nieuwer **Instellingen → Dashboards → Dashboard toevoegen** en kies bij de communitydashboards **Ketel · Remeha ESP-Link**. De naam in de kiezer kan bij een Engelstalige of Duitstalige interface **Boiler** of **Heizkessel** zijn. Herlaad de browser na installatie of een update om de keuze te zien.

Het kijkglas, de grafiek, de diagnose en de parameters gebruiken de Remeha-entiteiten van je eigen installatie. Temperatuurverschillen worden weergegeven in °C. Een verschil van 1 °C komt overeen met 1 K.

![Keteldashboard met kijkglas, aanvoer, retour en branderstatus](docs/screenshots/ketel-dashboard.jpg)

![Parametertabblad met instellingen voor Gebruiker en Installateur](docs/screenshots/ketel-parameters.jpg)

Je kunt het dashboard ook vanuit een leeg dashboard via de ruwe configuratie-editor toevoegen. Plaats op Home Assistant vóór 2026.5 deze configuratie in de editor:

```yaml
strategy:
  type: custom:remeha-esplink-ketel
```

Bij meerdere ketels gebruikt het dashboard standaard de eerste beschikbare Remeha ESP-Link-configuratie. Voeg onder `strategy` een `entry_id` toe om een specifieke ketel te kiezen. Je vindt die via **Instellingen → Apparaten & diensten → Remeha ESP-Link → ⋮ → Kopieer configuratie-ID** bij de betreffende configuratie.

## Parameterniveau

Kies onder **Instellingen → Apparaten & diensten → Remeha ESP-Link → Configureer** het hoogste parameterniveau. De lagere niveaus zijn dan ook zichtbaar. Een bestaande installatie begint op **Gebruiker**. Schakel **Wijzigingen toestaan** in wanneer Home Assistant als enige toepassing met de ESP-Link communiceert.

| Niveau | Wijzigbaar in Home Assistant |
| --- | --- |
| Gebruiker | P1–P8. P2 accepteert 60–65 °C. Een bestaande lagere waarde is zichtbaar. |
| Installateur | P23, P25–P29, P32–P33 en P40. De minimale cv-pompsnelheid kan hoogstens gelijk zijn aan de maximale. |
| Specialist | P73–P76 en P94, na validatie van de tweede parameterpagina. De minimale wachttijd kan hoogstens gelijk zijn aan de maximale. |

Beveiligingen, verbrandingsinstellingen en revisiespecifieke parameters hebben geen schrijfbediening. De niveaus regelen de toegang van deze integratie en gelden ook voor HA-serviceaanroepen. De benamingen en gebruikersbereiken volgen de [installatie- en servicehandleiding van de Calenta 40L](https://documentation.remeha.nl/wp-content/uploads/sites/68/2025/12/Installatie-en-servicehandleiding-Calenta-40L-NL-V10.pdf).

Home Assistant zet de eigen statuspeilingen tijdelijk stil tijdens een schrijftransactie, controleert de volledige parameterpagina vóór en na de wijziging en probeert bij een fout de oorspronkelijke pagina te herstellen. Als herstel of het verlaten van servicemodus niet kan worden bevestigd, blokkeert de integratie verdere wijzigingen, ook na een herstart. Controleer dan de ketel ter plaatse voordat je schrijfacties weer vrijgeeft.

Het meegeleverde dashboard is optioneel. Een eigen dashboard kun je blijven gebruiken.
