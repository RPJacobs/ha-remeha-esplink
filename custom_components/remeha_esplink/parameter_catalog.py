"""Calenta 40L parameter metadata shared by supported PCU-03 revisions."""

from dataclasses import dataclass

USER, INSTALLER, SPECIALIST, FACTORY = range(1, 5)
LEVELS = ("Gebruiker", "Installateur", "Specialist", "Fabriek")
PARAMETER_LEVEL = "parameter_level"
PAGE_SIZE = 64


def parameter_level(options):
    """Use the user level for existing entries and invalid saved options."""
    level = options.get(PARAMETER_LEVEL)
    return LEVELS.index(level) + 1 if level in LEVELS else USER


@dataclass(frozen=True)
class Parameter:
    """One field in the PCU-03 parameter image."""

    name: str
    offset: int
    level: int
    unit: str | None = None
    scale: int | float = 1
    signed: bool = False
    limits: tuple[int, int] | None = None
    choices: tuple[str, ...] = ()
    write: bool = False

    @property
    def page(self):
        return self.offset // PAGE_SIZE

    def raw(self, page):
        if page is None:
            return None
        value = page[self.offset % PAGE_SIZE]
        return value - 256 if self.signed and value >= 128 else value

    def display(self, raw):
        if raw is None:
            return None
        if self.choices:
            return self.choices[raw] if 0 <= raw < len(self.choices) else f"Onbekende waarde ({raw})"
        return round(raw * self.scale, 3)


# The user and installer fields are documented in Calenta 40L manual 126382-10.
# Specialist and factory offsets below are common to PCU-03 P1, P3, P4 and P5.
PARAMETERS = {
    "P1": Parameter("Maximale CV-aanvoertemperatuur", 0, USER, "°C", limits=(20, 90), write=True),
    "P2": Parameter("Tapwatertemperatuur", 1, USER, "°C", limits=(60, 65), write=True),
    "P3": Parameter("Cv en tapwater", 2, USER, choices=("Beide uit", "Beide aan", "Alleen cv", "Alleen tapwater"), write=True),
    "P4": Parameter("Tapwatercomfort", 3, USER, choices=("Comfort", "Eco", "Volgens thermostaat"), write=True),
    "P5": Parameter("Anticipatie aan-uitthermostaat", 4, USER, choices=("Uit", "Aan"), write=True),
    "P6": Parameter("Schermweergave ketel", 5, USER, choices=("Eenvoudig", "Uitgebreid", "Automatisch", "Automatisch met toetsvergrendeling"), write=True),
    "P7": Parameter("Pompnadraaitijd cv", 6, USER, "min", limits=(1, 99), write=True),
    "P8": Parameter("Schermhelderheid ketel", 7, USER, choices=("Gedimd", "Helder"), write=True),
    "P17": Parameter("Maximaal ventilatortoerental cv", 16, INSTALLER, "rpm", 100),
    "P18": Parameter("Maximaal ventilatortoerental tapwater", 17, INSTALLER, "rpm", 100),
    "P19": Parameter("Minimaal ventilatortoerental", 18, INSTALLER, "rpm", 100),
    "P20": Parameter("Correctiewaarde minimumtoerental", 19, INSTALLER),
    "P21": Parameter("Ventilatortoerental bij start", 20, INSTALLER, "rpm", 100),
    "P22": Parameter("Minimumwaterdruk", 21, INSTALLER, "bar", 0.1),
    "P23": Parameter("Maximale aanvoertemperatuur systeem", 22, INSTALLER, "°C", limits=(20, 90), write=True),
    "P25": Parameter("Buitentemperatuur bij voetpunt stooklijn", 24, INSTALLER, "°C", limits=(0, 30), write=True),
    "P26": Parameter("Aanvoertemperatuur bij voetpunt stooklijn", 25, INSTALLER, "°C", limits=(0, 90), write=True),
    "P27": Parameter("Minimum buitentemperatuur stooklijn", 26, INSTALLER, "°C", signed=True, limits=(-30, 0), write=True),
    "P28": Parameter("Minimale pompsnelheid cv", 27, INSTALLER, "%", 10, limits=(2, 10), write=True),
    "P29": Parameter("Maximale pompsnelheid cv", 28, INSTALLER, "%", 10, limits=(2, 10), write=True),
    "P30": Parameter("Temperatuur vorstbeveiliging", 29, INSTALLER, "°C", signed=True),
    "P31": Parameter("Legionellabeveiliging", 30, INSTALLER, choices=("Uit", "Aan", "Volgens thermostaat")),
    "P32": Parameter("Verhoging setpunt voorraadvat", 31, INSTALLER, "°C"),
    "P33": Parameter("Inschakelverschil voorraadvat", 32, INSTALLER, "°C"),
    "P34": Parameter("Stand driewegklep in rust", 33, INSTALLER, choices=("Cv", "Tapwater")),
    "P35": Parameter("Keteluitvoering", 34, INSTALLER, choices=("Combi", "Solo", "Comfortzuil")),
    "P36": Parameter("Functie blokkerende ingang", 35, INSTALLER, choices=("Cv-vrijgave", "Blokkering zonder vorstbeveiliging", "Blokkering met vorstbeveiliging", "Vergrendeling met vorstbeveiliging")),
    "P37": Parameter("Functie vrijgave-ingang", 36, INSTALLER, choices=("Tapwatervrijgave", "Brandervrijgave")),
    "P38": Parameter("Wachttijd vrijgave", 37, INSTALLER, "s"),
    "P39": Parameter("Schakeltijd externe klep", 38, INSTALLER, "s"),
    "P40": Parameter("Functie meldrelais", 39, INSTALLER, choices=("Bedrijf", "Storing")),
    "P41": Parameter("Gasdrukschakelaar aangesloten", 40, INSTALLER, choices=("Nee", "Ja")),
    "P42": Parameter("Warmteterugwinning aangesloten", 41, INSTALLER, choices=("Nee", "Ja")),
    "P43": Parameter("Fase- en nuldraadcontrole", 42, INSTALLER, choices=("Uit", "Aan")),
    "P44": Parameter("Type servicemelding", 43, INSTALLER, choices=("Uit", "A/B/C", "Instelbaar")),
    "P45": Parameter("Bedrijfsuren tot servicemelding", 44, INSTALLER, "h", 100),
    "P46": Parameter("Branderuren tot servicemelding", 45, INSTALLER, "h", 100),
    "P62": Parameter("Tapwaterdebiet bij minimumtoerental", 61, SPECIALIST, "L/min", 0.1),
    "P65": Parameter("Aantal ontluchtingscycli", 64, SPECIALIST),
    "P66": Parameter("Grens 1 voor temperatuurstijging", 65, SPECIALIST, "°C/s", 0.01),
    "P67": Parameter("Grens 2 voor temperatuurstijging", 66, SPECIALIST, "°C/s", 0.01),
    "P68": Parameter("Grens 3 voor temperatuurstijging", 67, SPECIALIST, "°C/s", 0.01),
    "P69": Parameter("Grensverschil tussen aanvoer en retour", 68, SPECIALIST, "°C"),
    "P70": Parameter("Temperatuurgrens voor moduleren", 69, SPECIALIST, "°C"),
    "P71": Parameter("Doelverschil cv-pomp", 70, SPECIALIST, "°C"),
    "P72": Parameter("Startstand cv-pomp", 71, SPECIALIST, "%"),
    "P73": Parameter("Schakelverschil cv", 72, SPECIALIST, "°C"),
    "P74": Parameter("Stabilisatietijd cv", 73, SPECIALIST, "s"),
    "P75": Parameter("Minimale wachttijd voor herstart", 74, SPECIALIST, "min"),
    "P76": Parameter("Maximale wachttijd voor herstart", 75, SPECIALIST, "min"),
    "P77": Parameter("Absolute toerentalgrens cv", 76, SPECIALIST, "rpm", 100),
    "P78": Parameter("Absolute toerentalgrens tapwater", 77, SPECIALIST, "rpm", 100),
    "P79": Parameter("Doelverschil tapwaterpomp", 78, SPECIALIST, "°C"),
    "P80": Parameter("Minimale snelheid tapwaterpomp", 79, SPECIALIST, "%"),
    "P81": Parameter("Maximale snelheid tapwaterpomp", 80, SPECIALIST, "%"),
    "P82": Parameter("Startstand tapwaterpomp", 81, SPECIALIST, "%"),
    "P83": Parameter("Opwarminterval cv", 82, SPECIALIST, "min"),
    "P84": Parameter("Opwarminterval warmhouden", 83, SPECIALIST, "min"),
    "P85": Parameter("Schakelverschil warmhouden", 84, SPECIALIST, "°C"),
    "P86": Parameter("Correctie warmhoudtemperatuur", 85, SPECIALIST, "°C", signed=True),
    "P87": Parameter("Verhoging inschakelpunt tapwater", 86, SPECIALIST),
    "P88": Parameter("Schakelverschil tapwater", 87, SPECIALIST, "°C"),
    "P89": Parameter("Temperatuurcorrectie tapwater", 88, SPECIALIST, "°C"),
    "P90": Parameter("Correctie platenwisselaar", 89, SPECIALIST, "°C"),
    "P91": Parameter("Verhouding aanvoer-retour bij tapwaterpomp op 20%", 90, SPECIALIST, "%"),
    "P92": Parameter("Verhouding aanvoer-retour bij tapwaterpomp op 100%", 91, SPECIALIST, "%"),
    "P93": Parameter("Vertraging tapwaterpomp", 92, SPECIALIST, "s", 10),
    "P94": Parameter("Nadraaitijd tapwaterpomp", 93, SPECIALIST, "s"),
    "P95": Parameter("Regelfactor tapwater", 94, SPECIALIST),
    "P96": Parameter("Minimumdebiet voor tapdetectie", 95, SPECIALIST, "L/min", 0.1),
    "P97": Parameter("Type tapwatersensor", 96, SPECIALIST, choices=("Debietsensor", "Doorstroomschakelaar")),
    "P98": Parameter("Timing tapdetectie", 97, SPECIALIST),
    "P99": Parameter("Stabilisatietijd tapwater", 98, SPECIALIST, "s", 10),
    "P100": Parameter("Temperatuurstijging tapwater", 99, SPECIALIST, "°C/s", 0.01),
    "P101": Parameter("Uitschakelgrens tapwaterbooster", 100, SPECIALIST, "°C"),
    "P102": Parameter("Tapwaterregelaar bij start", 101, SPECIALIST),
    "P103": Parameter("Voorsturing tapwater", 102, SPECIALIST),
    "P104": Parameter("Tapwaterregeling bij debietverandering", 103, SPECIALIST),
    "P105": Parameter("Temperatuurcorrectie voorraadvat", 104, SPECIALIST, "°C"),
    "P106": Parameter("Inschakeldrempel voorraadvatpomp", 105, SPECIALIST, "°C", signed=True),
    "P107": Parameter("Nadraaitijd voorraadvatpomp", 106, SPECIALIST, "s"),
    "P108": Parameter("Ventilatietijd vóór ontsteking", 107, FACTORY, "s"),
    "P109": Parameter("Ventilatietijd na branderstop", 108, FACTORY, "s"),
    "P110": Parameter("Absolute aanvoertemperatuurgrens", 109, FACTORY, "°C"),
    "P111": Parameter("Ventilatorpulsen", 110, FACTORY),
    "P112": Parameter("Ventilatorregeling P-factor", 111, FACTORY),
    "P113": Parameter("Ventilatorregeling I-factor", 112, FACTORY),
    "P114": Parameter("Cv-regeling P-factor", 113, FACTORY),
    "P115": Parameter("Cv-regeling I-factor", 114, FACTORY),
    "P116": Parameter("Cv-regeling bij daling P-factor", 115, FACTORY),
    "P117": Parameter("Cv-regeling bij daling I-factor", 116, FACTORY),
    "P118": Parameter("Tapwaterregeling P-factor", 117, FACTORY),
    "P119": Parameter("Tapwaterregeling I-factor", 118, FACTORY),
    "P120": Parameter("Cv-pompregeling I-factor", 119, FACTORY),
    "P121": Parameter("Tapwaterpompregeling I-factor", 120, FACTORY),
    "P122": Parameter("Ventilatortoerental bij nul vermogen", 121, FACTORY),
    "P123": Parameter("Vermogensreferentie ventilator", 122, FACTORY),
    "P124": Parameter("Roodkanaal schermverlichting", 123, FACTORY),
    "P125": Parameter("Blauwkanaal schermverlichting", 124, FACTORY),
    "P126": Parameter("Groenkanaal schermverlichting", 125, FACTORY),
}
