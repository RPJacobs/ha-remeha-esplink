"""Dutch explanations for Calenta 40L live diagnostics."""

# Remeha Calenta 40L installatie- en servicehandleiding 126382-10, §9.2.2 and §11.
STATUS = {
    0: "Ketel staat stand-by",
    1: "Ketel bereidt een start voor",
    2: "Brander start op",
    3: "Brander verwarmt de cv",
    4: "Brander verwarmt het tapwater",
    5: "Brander schakelt uit",
    6: "Warmtevraag is voorbij",
    8: "Brander pauzeert door de regeling",
    9: "Ketel is tijdelijk geblokkeerd",
    11: "Ketel draait het ontluchtingsprogramma",
}

PHASES = {
    0: "Ketel staat stand-by",
    1: "Ketel wacht om snel achter elkaar starten te voorkomen",
    2: "Driewegklep wisselt van stand",
    3: "Circulatiepomp start",
    4: "Ketel wacht op de juiste temperaturen om te ontsteken",
    10: "Ketel opent een externe klep",
    11: "Ventilator gaat sneller draaien",
    13: "Ventilator spoelt vóór de ontsteking",
    14: "Ketel wacht op toestemming om te starten",
    15: "Ketel schakelt de brander in",
    17: "Brander bereidt ontsteking voor",
    18: "Brander ontsteekt",
    19: "Ketel controleert of er een vlam is",
    20: "Ventilator spoelt tussen ontstekingspogingen",
    30: "Ketel regelt de watertemperatuur",
    31: "Ketel begrenst de verwarming vanwege het temperatuurverschil tussen aanvoer en retour",
    32: "Ketel stuurt het brandervermogen bij",
    33: "Water warmt snel op. Ketel verlaagt het vermogen",
    34: "Water warmt snel op. Ketel draait op laag vermogen",
    35: "Water warmt te snel op. Ketel blokkeert tijdelijk",
    36: "Ketel verhoogt het vermogen om de vlam stabiel te houden",
    37: "Ketel wacht tot de temperatuur stabiel is",
    38: "Ketel start vanuit koude toestand",
    40: "Brander is uit",
    41: "Ventilator draait nog even door",
    42: "Ketel sluit een externe klep",
    43: "Ketel bewaakt de rookgasrecirculatie",
    44: "Ventilator stopt",
    60: "Circulatiepomp draait nog even door",
    61: "Circulatiepomp is uit",
    62: "Driewegklep wisselt van stand",
    63: "Wachttijd voor een volgende branderstart gaat in",
}

BLOCKING = {
    0: "Ketel meldt een fout in de instellingen",
    1: "Aanvoerwater is heter dan de grenswaarde",
    2: "Aanvoerwater warmt te snel op",
    7: "Aanvoer en retour verschillen te veel in temperatuur",
    8: "Ketel wacht op een extern vrijgavesignaal",
    9: "Fase en nul van de voeding zijn verwisseld",
    10: "Een extern signaal blokkeert de ketel",
    11: "Externe blokkering of vorstbeveiliging is actief",
    13: "Geen goede verbinding met de uitbreidingsprint",
    14: "Cv-waterdruk is te laag",
    15: "Gasdruk is te laag",
    16: "Veiligheidsprint wordt niet herkend of is verkeerd ingesteld",
    17: "Fout in de standaardinstellingen van de ketel",
    18: "Geheugenmodule wordt niet herkend of is verkeerd ingesteld",
    19: "Ketel herkent de toestelinstellingen niet",
    20: "Ketel initialiseert de instellingen",
    21: "Geen goede verbinding met de veiligheidsprint",
    22: "Brander is tijdens bedrijf zijn vlam kwijtgeraakt",
    25: "Veiligheidsprint meldt een interne fout",
    255: "Geen actieve blokkering",
}

LOCKOUT = {
    0: "Geheugenmodule voor instellingen ontbreekt",
    1: "Ketel meldt ongeldige veiligheidsinstellingen",
    2: "Kortsluiting in de aanvoersensor",
    3: "Verbinding met de aanvoersensor is onderbroken",
    4: "Warmtewisselaar is te koud",
    5: "Warmtewisselaar is te heet",
    6: "Kortsluiting in de retoursensor",
    7: "Verbinding met de retoursensor is onderbroken",
    8: "Retourwater is te koud",
    9: "Retourwater is te heet",
    10: "Aanvoer en retour verschillen te veel in temperatuur",
    11: "Aanvoer en retour verschillen te veel in temperatuur",
    12: "Beveiliging is ingegrepen omdat de warmtewisselaar te heet is",
    14: "Brander kon vijf keer achter elkaar niet starten",
    16: "Ketel meet ten onrechte een vlamsignaal",
    17: "Veiligheidsprint meldt een fout bij de gasklep",
    34: "Ventilator meldt een storing",
    35: "Ketel detecteert verwisselde aanvoer en retour",
    36: "Brander is vijf keer zijn vlam kwijtgeraakt",
    37: "Geen goede verbinding met de veiligheidsprint",
    38: "Geen goede verbinding met de uitbreidingsprint",
    39: "Een extern signaal houdt de ketel vergrendeld",
    40: "Test van de warmteterugwinning is mislukt",
    255: "Geen actieve vergrendeling",
}

VALVE = {
    "ch": "Klep staat op centrale verwarming",
    "dhw": "Klep staat op tapwater",
}

DIAGNOSTIC_TEXT = {
    "status_code": STATUS,
    "substatus_code": PHASES,
    "blocking_code": BLOCKING,
    "lockout_code": LOCKOUT,
    "three_way_valve": VALVE,
}


def describe_diagnostic(key, code, status, blocking_code=None):
    """Return text for a raw diagnostic, using status where codes overlap."""
    if code is None:
        return None
    if key == "substatus_code":
        # The serial frame can report an operating phase alongside a blockage.
        if status == 9 and code == blocking_code and code != 255:
            return BLOCKING.get(code, f"Onbekende blokkeringscode Su:{code}")
        if status == 8 and code == 0:
            return "Ketel wacht tot de brander weer mag starten"
    if key == "lockout_code" and code != 255:
        return LOCKOUT.get(code, f"Onbekende storingscode E:{code:02d}")
    return DIAGNOSTIC_TEXT[key].get(code, f"Onbekende code: {code}")
