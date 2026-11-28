# Remeha ESP-Link voor Home Assistant

Een lokale, alleen-lezen HACS-integratie voor een Remeha Calenta 40L via de transparante TCP-brug van ESP-Link. Home Assistant leest rechtstreeks de ketel uit, zonder PHP, MQTT of een webdashboard.

## Installeren

1. Voeg dit GitHub-project als **aangepaste repository** toe aan HACS met categorie **Integratie**.
2. Download **Remeha ESP-Link** en herstart Home Assistant.
3. Kies **Instellingen → Apparaten & diensten → Integratie toevoegen → Remeha ESP-Link**.
4. Vul het IP-adres of de hostnaam in van je ESP-Link-module. De standaardpoort is **23**. De geteste seriële instelling is **9600 baud**.

De integratie verzamelt onder meer aanvoer, retour, druk, pomp, ventilator, branderactiviteit, warmtevraag, boilervattemperatuur, setpoints en diagnosecodes. Een ontbrekende temperatuursensor levert geen numerieke waarde op. Er volgt elke tien seconden één statusaanvraag voor alle entiteiten. Statusframes worden op lengte, adres, type en CRC gecontroleerd.

De ESP-Link-brug kan verkeer van verschillende clients mengen. Gebruik tijdens normaal bedrijf bij voorkeur één toepassing die de ketel actief peilt. Laat TCP-poort 23 uitsluitend bereikbaar op het lokale netwerk voor vertrouwde clients.

Deze versie ondersteunt het uitlezen van bedrijfsstatus. Ze wijzigt geen ketelparameters en migreert geen bestaande Home Assistant-entiteiten.
