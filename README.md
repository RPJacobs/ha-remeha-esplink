# Remeha ESP-Link voor Home Assistant

Een lokale HACS-integratie voor een Remeha Calenta 40L via de transparante TCP-brug van ESP-Link. Home Assistant leest rechtstreeks de ketel uit, zonder PHP, MQTT of een webdashboard.

## Installeren

1. Voeg dit GitHub-project als **aangepaste repository** toe aan HACS met categorie **Integratie**.
2. Download **Remeha ESP-Link** en herstart Home Assistant.
3. Kies **Instellingen → Apparaten & diensten → Integratie toevoegen → Remeha ESP-Link**.
4. Vul het IP-adres of de hostnaam in van je ESP-Link-module. De standaardpoort is **23**. De geteste seriële instelling is **9600 baud**.

De integratie verzamelt onder meer aanvoer, retour, druk, pomp, ventilator, branderactiviteit, warmtevraag, boilervattemperatuur, setpoints en diagnosecodes. Een ontbrekende temperatuursensor levert geen numerieke waarde op. Er volgt elke tien seconden één statusaanvraag voor alle entiteiten. Statusframes worden op lengte, adres, type en CRC gecontroleerd.

De ESP-Link-brug kan verkeer van verschillende clients mengen. Gebruik tijdens normaal bedrijf bij voorkeur één toepassing die de ketel actief peilt. Laat TCP-poort 23 uitsluitend bereikbaar op het lokale netwerk voor vertrouwde clients.

## P1 en P2 wijzigen

Schrijven staat standaard uit. Stop alle andere software die rechtstreeks met de ESP-Link praat voordat je bij de integratie-opties **P1 en P2 wijzigen** inschakelt. Een gesloten browsertab is onvoldoende wanneer een server of automatisering op de achtergrond blijft peilen.

- **P1** is de maximale CV-aanvoertemperatuur (20–90 °C).
- **P2** is het tapwater-setpoint. Via deze integratie kun je alleen 60–65 °C instellen. Een bestaande lagere waarde kan wel worden uitgelezen.

Home Assistant zet de eigen statuspeilingen tijdelijk stil tijdens een schrijftransactie, controleert de volledige parameterpagina vóór en na de wijziging en probeert bij een fout de oorspronkelijke pagina te herstellen. Als herstel of het verlaten van servicemodus niet kan worden bevestigd, blokkeert de integratie verdere wijzigingen, ook na een herstart. Controleer dan de ketel ter plaatse voordat je schrijfacties weer vrijgeeft.

De integratie migreert geen bestaande Home Assistant-entiteiten of dashboards.
