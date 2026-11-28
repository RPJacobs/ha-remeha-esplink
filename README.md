# Remeha ESP-Link voor Home Assistant

Een lokale HACS-integratie voor een Remeha Calenta 40L via de transparante TCP-brug van ESP-Link. Home Assistant leest rechtstreeks de ketel uit, zonder PHP, MQTT of een webdashboard.

## Installeren

1. Voeg dit GitHub-project als **aangepaste repository** toe aan HACS met categorie **Integratie**.
2. Download **Remeha ESP-Link** en herstart Home Assistant.
3. Kies **Instellingen → Apparaten & diensten → Integratie toevoegen → Remeha ESP-Link**.
4. Vul het IP-adres of de hostnaam in van je ESP-Link-module. De standaardpoort is **23**. De geteste seriële instelling is **9600 baud**.

De integratie verzamelt onder meer aanvoer, retour, druk, pomp, ventilator, branderactiviteit, warmtevraag, boilervattemperatuur, setpoints en diagnosecodes. Een ontbrekende temperatuursensor levert geen numerieke waarde op. Er volgt elke tien seconden één statusaanvraag voor alle entiteiten. Statusframes worden op lengte, adres, type en CRC gecontroleerd.

De ESP-Link-brug kan verkeer van verschillende clients mengen. Gebruik tijdens normaal bedrijf bij voorkeur één toepassing die de ketel actief peilt. Laat TCP-poort 23 uitsluitend bereikbaar op het lokale netwerk voor vertrouwde clients.

## Parameterniveau

Kies onder **Instellingen → Apparaten & diensten → Remeha ESP-Link → Configureer** het hoogste parameterniveau. De lagere niveaus zijn dan ook zichtbaar. Een bestaande installatie begint op **Gebruiker**. Schakel **Wijzigingen toestaan** in wanneer Home Assistant als enige toepassing met de ESP-Link communiceert.

| Niveau | Wijzigbaar in Home Assistant |
| --- | --- |
| Gebruiker | P1–P8. P2 accepteert 60–65 °C. Een bestaande lagere waarde is zichtbaar. |
| Installateur | P23 en P25–P29. De minimale cv-pompsnelheid kan hoogstens gelijk zijn aan de maximale. |
| Specialist | Gemeenschappelijke PCU-03-parameters uitlezen wanneer de tweede parameterpagina een geldige CRC heeft. |
| Fabriek | Gemeenschappelijke PCU-03-fabrieksparameters uitlezen wanneer de tweede parameterpagina een geldige CRC heeft. |

Beveiligingen, verbrandingsinstellingen en revisiespecifieke parameters hebben geen schrijfbediening. De niveaus regelen de toegang van deze integratie en gelden ook voor HA-serviceaanroepen. De benamingen en gebruikersbereiken volgen de [installatie- en servicehandleiding van de Calenta 40L](https://documentation.remeha.nl/wp-content/uploads/sites/68/2025/12/Installatie-en-servicehandleiding-Calenta-40L-NL-V10.pdf).

Home Assistant zet de eigen statuspeilingen tijdelijk stil tijdens een schrijftransactie, controleert de volledige parameterpagina vóór en na de wijziging en probeert bij een fout de oorspronkelijke pagina te herstellen. Als herstel of het verlaten van servicemodus niet kan worden bevestigd, blokkeert de integratie verdere wijzigingen, ook na een herstart. Controleer dan de ketel ter plaatse voordat je schrijfacties weer vrijgeeft.

De integratie migreert geen bestaande Home Assistant-entiteiten of dashboards.
