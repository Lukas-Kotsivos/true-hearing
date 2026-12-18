"""Leitungen des Hörwegs: was von welchem Teil zu welchem Teil fließt (nach Vorbild der Hörbahn im Gehirn).

Jede Leitung hat einen festen Namen, Absender, Empfänger, Takt (Werte je Sekunde), Wertebereich und Inhalt.
"rueck" = Rückmeldung von oben nach unten (im Gehirn gibt es davon fast so viele wie nach oben).
Ein Teil, das noch nicht gebaut ist, steht als Steckplatz drin: Die Leitung ist vorbereitet, der Empfänger nutzt bis
dahin einen festen Wert oder seine eigene Ersatzrechnung (das steht bei "bis_dahin").
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Leitung:
    name: str
    von: str
    nach: str
    takt_hz: float
    bereich: str
    inhalt: str
    rueck: bool = False
    bis_dahin: str = ""


# Teile und ihr Bau-Stand (gebaut = Rechenschritt + Leitungen + Prüfung fertig)
TEILE = {
    "mikrofon": "gebaut",
    "mittelohr": "gebaut",          # true_hearing/ohr/mittelohr.py (Stufe 1)
    "innenohr": "gebaut",           # true_hearing/ohr/innenohr.py (Stufe 1)
    "hoernerv": "gebaut",           # true_hearing/ohr/hoernerv_fasern.py (Stufe 2)
    "schneckenkern": "gebaut",      # true_hearing/hirnstamm/schneckenkern_zellen.py (Stufe 3)
    "eigenbewegung": "steckplatz",  # Kopf-, Kiefer-, Stimmbewegung (Körper/Sprechen), Gesamtplan aller Gehirnteile
    "olive": "steckplatz",          # Stufe 4
    "schleifenbahn": "steckplatz",  # Stufe 4
    "huegel": "steckplatz",         # Stufe 5 (unterer Hügel)
    "thalamus": "steckplatz",       # Stufe 5
    "hoerrinde": "steckplatz",      # Stufe 6
    "aufmerksamkeit": "steckplatz", # von außerhalb des Hörwegs (Stirnhirn), Gesamtplan aller Gehirnteile
}

LEITUNGEN = [
    Leitung("mikrofon.ton", "mikrofon", "mittelohr", 16000, "-1..1", "Schalldruck am Mikrofon"),
    Leitung("mittelohr.schwingung", "mittelohr", "innenohr", 16000, "-1..1",
            "Schwingung am ovalen Fenster: Gehörgang-Anhebung um 3 kHz, Mittelohr-Bandpass, Steigbügelreflex"),
    Leitung("innenohr.haarzellen", "innenohr", "hoernerv", 16000, "64 Orte, >= 0",
            "Signal der inneren Haarzellen je Ort (gleichgerichtet, Feinstruktur bis ~1 kHz)"),
    Leitung("hoernerv.fasern", "hoernerv", "schneckenkern", 16000, "je Sorte 64 Orte, 0..~800 Spitzen/s",
            "Feuerrate je Ort für drei Fasersorten (hohe, mittlere, niedrige Grundaktivität), im Takt der Schwingung"),
    Leitung("schneckenkern.busch", "schneckenkern", "olive", 16000, "64 Orte, Spitzen/s",
            "Buschzellen: Takt der Schwingung, genauer als im Nerv (für Richtung und Tonhöhe)"),
    Leitung("schneckenkern.oktopus", "schneckenkern", "schleifenbahn", 1000, "64 Orte, 0..1",
            "Oktopuszellen: Einsatz eines Lautes über viele Tonhöhen, auf ~1 ms genau"),
    Leitung("schneckenkern.stern", "schneckenkern", "huegel", 1000, "64 Orte, 0..1",
            "T-Sternzellen: Klangprofil je Tonhöhe, gleich von leise bis laut und robust im Lärm"),
    Leitung("schneckenkern.stern_schleife", "schneckenkern", "schleifenbahn", 1000, "64 Orte, 0..1",
            "T-Sternzellen auch an die Schleifenbahn"),
    Leitung("schneckenkern.spindel", "schneckenkern", "huegel", 1000, "64 Orte, 0..1",
            "Spindelzellen: Kerben und Kanten im Spektrum, eigene Geräusche abgezogen"),
    Leitung("eigenbewegung.geraeusch", "eigenbewegung", "schneckenkern", 100, "64 Orte, 0..1",
            "Erwartetes eigenes Geräusch (Kauen, Kopf, eigene Stimme) je Tonhöhe", rueck=True,
            bis_dahin="keins (nichts abgezogen)"),
    Leitung("olive.moc_staerke", "olive", "innenohr", 1000, "0..2",
            "Rückmeldung an die äußeren Haarzellen: wie stark die Verstärkung im Dauerlärm zurückgenommen wird",
            rueck=True, bis_dahin="Innenohr rechnet die Lärm-Rückmeldung selbst mit Stärke 1"),
    Leitung("hirnstamm.reflex_staerke", "olive", "mittelohr", 1000, "0..1",
            "Steuerung des Steigbügelreflexes aus dem Hirnstamm", rueck=True, bis_dahin="fest 1"),
    Leitung("aufmerksamkeit.hoeren", "aufmerksamkeit", "olive", 10, "0..2",
            "Wie sehr gerade zugehört wird (0 abgeschirmt, 1 normal, 2 volle Zuwendung im Lärm)", rueck=True,
            bis_dahin="fest 1"),
]

# Wo ein gebautes Teil die Leitung annimmt (Teil -> {Leitung: Parameter beim Aufruf})
ANNAHME = {
    "mittelohr": {"mittelohr.schwingung": "Rückgabe", "mikrofon.ton": "y", "hirnstamm.reflex_staerke": "reflex_oben"},
    "innenohr": {"mittelohr.schwingung": "y", "olive.moc_staerke": "moc", "innenohr.haarzellen": "Rückgabe"},
    "hoernerv": {"innenohr.haarzellen": "haarzellen", "hoernerv.fasern": "Rückgabe"},
    "schneckenkern": {"hoernerv.fasern": "fasern", "eigenbewegung.geraeusch": "eigenbewegung",
                      "schneckenkern.busch": "Rückgabe", "schneckenkern.oktopus": "Rückgabe",
                      "schneckenkern.stern": "Rückgabe", "schneckenkern.stern_schleife": "Rückgabe",
                      "schneckenkern.spindel": "Rückgabe"},
}


def von(teil):
    return [l for l in LEITUNGEN if l.von == teil]


def nach(teil):
    return [l for l in LEITUNGEN if l.nach == teil]
