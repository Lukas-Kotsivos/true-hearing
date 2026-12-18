"""Leitungen des Hörwegs im gemeinsamen Format aller Gehirnteile (Vorbild: die Hörbahn im Gehirn).

Format (für alle Gehirnteile gleich, abgestimmt mit dem Bauplan aller Gehirnteile):
- Name einer Leitung = "von>ziel" mit den Bausteinnamen (ids) aus dem Gehirnnetz (gehirn-netz/netz.txt).
  Teile, die es im Gehirn auf beiden Seiten gibt, bekommen später die Endung __l / __r (ab dem Thalamus aufwärts).
- Takt: "ton" = jede Abtastprobe (16 kHz, nur bis zum Schneckenkern und für Zeitunterschiede der Ohren nötig),
  "schnell" = 1 ms (alles bis zum Hügel), "mittel" = 10 ms (Thalamus, Rinde, Mandelkern), "langsam" = 100 ms,
  "ereignis" = einzelne Meldung mit Zeitpunkt (ms seit gemeinsamem Uhrstart).
- Wertart je Feld: "aktivitaet" 0..1, "erregend" 0..1, "hemmend" 0..1, "stellend" 0..2 (1 = neutral),
  "physikalisch" = eigene Einheit (Schalldruck, Feuerrate, Sekunden), nur auf Takt "ton" und für die Richtung.
  Mehrkanalige Felder sind eine Liste je Takt, die Kanalzahl steht im Feld (kanaele).
- Der Verzug gehört zur Leitung (verzug_ms), nicht zum Teil. Wo er heute schon im Rechenschritt des Empfängers steckt,
  steht das bei verzug_im_teil (dann darf er beim Verbinden nicht noch einmal dazukommen).
- Steckplatz = die Leitung gibt es, aber ihr Absender ist noch nicht gebaut. Sie liefert den Ruhewert (0, bei
  "stellend" 1) und das Zeichen "leer". Der Empfänger muss damit fehlerfrei laufen.
- "intern" = Absender und Empfänger rechnet heute derselbe Rechenschritt (z. B. Außenohr und Mittelohr in Mittelohr);
  die Leitung steht trotzdem hier, damit das Netz vollständig ist.
"""
from dataclasses import dataclass

import numpy as np

TAKTE_MS = {"ton": 1000 / 16000, "schnell": 1.0, "mittel": 10.0, "langsam": 100.0, "ereignis": None}
WERTARTEN = ("aktivitaet", "erregend", "hemmend", "stellend", "physikalisch")
ORTE = 64      # Frequenzorte der Schnecke im Rechenschritt (true_hearing.ohr.schnecke)


@dataclass(frozen=True)
class Feld:
    name: str
    kanaele: int          # 1 = ein Wert je Takt
    wertart: str
    inhalt: str
    bereich: str = ""     # nur bei "physikalisch" nötig

    @property
    def ruhewert(self):
        return 1.0 if self.wertart == "stellend" else 0.0


@dataclass(frozen=True)
class Leitung:
    von: str
    nach: str
    takt: str
    felder: tuple
    rueck: bool = False           # Rückmeldung von oben nach unten
    verzug_ms: float = 0.0
    verzug_im_teil: str = ""      # Rechenschritt, der den Verzug heute schon selbst einrechnet
    intern: bool = False
    steckplatz: bool = False      # Leitung selbst noch leer, auch wenn der Absender gebaut ist
    hinweis: str = ""

    @property
    def name(self):
        return f"{self.von}>{self.nach}"


# Bausteine des Hörwegs: id aus netz.txt -> (Stand, Rechenschritt im Code)
# "gebaut" = Rechenschritt + Leitungen + Prüfung fertig, "steckplatz" = noch nicht gebaut (Leitung liefert Ruhewert)
TEILE = {
    "mikro": ("gebaut", "Mikrofon"),
    "aussen": ("gebaut", "Mittelohr"),            # Gehörgang-Anhebung, true_hearing/ohr/mittelohr.py (Stufe 1)
    "si_mittelohr": ("gebaut", "Mittelohr"),
    "si_ohrmuskeln": ("gebaut", "Mittelohr"),     # Steigbügelreflex
    "schnecke": ("gebaut", "Innenohr"),           # Schnecke als Ganzes, true_hearing/ohr/innenohr.py (Stufe 1)
    "si_basilar": ("gebaut", "Innenohr"),
    "si_aeussere_hz": ("gebaut", "Innenohr"),
    "si_innere_hz": ("gebaut", "Innenohr"),
    "nerv": ("gebaut", "Hoerfasern"),             # hohe Grundaktivität, true_hearing/ohr/hoernerv_fasern.py (Stufe 2)
    "si_nerv_mittel": ("gebaut", "Hoerfasern"),   # mittlere Grundaktivität (id im Netz noch als Lücke gemeldet)
    "si_leise": ("gebaut", "Hoerfasern"),         # niedrige Grundaktivität, für Lautes und Lärm
    "kern": ("gebaut", "Schneckenkernzellen"),    # vorderer Schneckenkern, hirnstamm/schneckenkern_zellen.py (Stufe 3)
    "hs_dcn": ("gebaut", "Schneckenkernzellen"),  # hinterer Schneckenkern (Spindelzellen)
    "hs_trigsens": ("steckplatz", None),          # meldet eigene Mund-/Kieferbewegung
    "olive": ("gebaut", "Olive"),                 # hirnstamm/olive_zellen.py (Stufe 4)
    "hs_olivoc": ("gebaut", "Olive"),             # Ohr-Rückregler (Olive.moc_staerke)
    "hs_facialis": ("gebaut", "Olive"),           # Reflexbogen zum Steigbügelmuskel (Olive.reflex_staerke)
    "hs_lemniscus": ("gebaut", "Schleifenbahn"),  # hirnstamm/olive_zellen.py (Stufe 4)
    "colli": ("gebaut", "Huegel"),                # unterer Hügel, hirnstamm/huegel.py (Stufe 5)
    "thal": ("gebaut", "Thalamus"),               # thalamus_kerne.py (Stufe 5)
    "neben": ("gebaut", "Thalamus"),              # Notfall-Nebenweg (Schnellweg)
    "rtn": ("gebaut", "Thalamus"),                # Torschale: im Rechenschritt nur das Tor (Aufmerksamkeit mal Wachsein)
    "links": ("steckplatz", None),                # Hörrinde links (Stufe 6)
    "rechtsr": ("steckplatz", None),              # Hörrinde rechts (Stufe 6)
    "mandel": ("steckplatz", None),               # Mandelkern (Gefühlsentstehung)
    "aufm": ("steckplatz", None),                 # Aufmerksamkeit (Stirn-/Scheitelhirn)
    "hs_retik": ("steckplatz", None),             # Wecksystem (Schlaf/Wach)
}

_ton = "ton"
_ruf = ("profil", "einsatz", "lautheit", "modulation", "tonhoehe", "seite")
LEITUNGEN = [
    # Ohr
    Leitung("mikro", "aussen", _ton, (Feld("ton", 1, "physikalisch", "Schalldruck am Mikrofon", "-1..1"),)),
    Leitung("aussen", "si_mittelohr", _ton, (Feld("ton", 1, "physikalisch", "Schall am Trommelfell", "-1..1"),),
            intern=True),
    Leitung("si_mittelohr", "schnecke", _ton,
            (Feld("schwingung", 1, "physikalisch", "Schwingung am ovalen Fenster", "-1..1"),)),
    Leitung("hs_facialis", "si_ohrmuskeln", "schnell",
            (Feld("reflex", 1, "stellend", "Stärke des Steigbügelreflexes von oben (0 aus, 1 normal)"),),
            rueck=True, verzug_ms=60, verzug_im_teil="Mittelohr",
            hinweis="Vereinfachung: den Pegel für den Reflex misst Mittelohr selbst (Weg kern>hs_facialis)"),
    Leitung("si_basilar", "si_aeussere_hz", _ton,
            (Feld("schwingung", ORTE, "physikalisch", "Schwingung je Ort", "-1..1"),), intern=True),
    Leitung("si_aeussere_hz", "si_basilar", _ton,
            (Feld("verstaerkung", ORTE, "physikalisch", "Verstärkung leiser Töne, gestaucht", "dB"),), intern=True),
    Leitung("si_basilar", "si_innere_hz", _ton,
            (Feld("schwingung", ORTE, "physikalisch", "verstärkte Schwingung je Ort", "-1..1"),), intern=True),
    Leitung("hs_olivoc", "si_aeussere_hz", "schnell",
            (Feld("moc", 1, "stellend", "Wie stark die Verstärkung im Dauerlärm zurückgenommen wird"),),
            rueck=True, verzug_ms=25, verzug_im_teil="Innenohr",
            hinweis="Vereinfachung: den Lärmpegel je Ort misst Innenohr selbst (Weg kern>hs_olivoc)"),
    Leitung("si_innere_hz", "nerv", _ton,
            (Feld("haarzellen", ORTE, "physikalisch", "gleichgerichtetes Signal je Ort, Takt bis ~1 kHz", ">= 0"),),
            hinweis="geht an alle drei Fasersorten (nerv, si_nerv_mittel, si_leise)"),
    # Hörnerv -> Schneckenkern
    Leitung("nerv", "kern", _ton, (Feld("hoch", ORTE, "physikalisch", "Fasern hoher Grundaktivität", "Spitzen/s"),)),
    Leitung("si_nerv_mittel", "kern", _ton,
            (Feld("mittel", ORTE, "physikalisch", "Fasern mittlerer Grundaktivität", "Spitzen/s"),)),
    Leitung("si_leise", "kern", _ton,
            (Feld("niedrig", ORTE, "physikalisch", "Fasern niedriger Grundaktivität (Lautes, Lärm)", "Spitzen/s"),)),
    Leitung("nerv", "hs_dcn", _ton, (Feld("hoch", ORTE, "physikalisch", "Fasern hoher Grundaktivität", "Spitzen/s"),)),
    Leitung("si_leise", "hs_dcn", _ton, (Feld("niedrig", ORTE, "physikalisch", "Fasern für Lautes", "Spitzen/s"),)),
    Leitung("hs_trigsens", "hs_dcn", "mittel",
            (Feld("eigenbewegung", ORTE, "hemmend", "erwartetes eigenes Geräusch (Kauen, Kopf, Stimme) je Ort"),),
            rueck=True),
    # Schneckenkern -> oben
    Leitung("kern", "olive", _ton,
            (Feld("busch", ORTE, "physikalisch", "Buschzellen: Takt der Schwingung, genauer als im Nerv", "Spitzen/s"),),
            hinweis="mit zwei Mikrofonen kern__l>olive und kern__r>olive"),
    Leitung("kern", "hs_lemniscus", "schnell",
            (Feld("oktopus", ORTE, "aktivitaet", "Oktopuszellen: Einsatz eines Lautes, auf ~1 ms genau"),)),
    Leitung("kern", "colli", "schnell",
            (Feld("stern", ORTE, "aktivitaet", "T-Sternzellen: Klangprofil, gleich von leise bis laut, robust im Lärm"),
             Feld("lautheit", 1, "aktivitaet", "Lautheit über alle Orte"),
             Feld("busch", ORTE, "physikalisch", "Buschzellen für die Tonhöhe aus dem Zeitmuster", "Spitzen/s, Takt ton"))),
    Leitung("hs_dcn", "colli", "schnell",
            (Feld("spindel", ORTE, "aktivitaet", "Spindelzellen: Kerben und Kanten im Spektrum, Eigengeräusch abgezogen"),)),
    # Olive, seitliche Schleife -> Hügel
    Leitung("olive", "colli", _ton,
            (Feld("richtung", 2, "physikalisch", "Zeitunterschied der Ohren und Pegelvergleich; leer bei 1 Mikrofon",
                  "s -0,0007..0,0007 / -1..1"),)),
    Leitung("hs_lemniscus", "colli", "schnell",
            (Feld("einsatz", ORTE, "erregend", "erste Einsätze, Echos 2-20 ms danach gehemmt"),
             Feld("hemmung", ORTE, "hemmend", "Hemmung nach jedem Einsatz (Echo unterdrücken)"))),
    # Hügel -> Thalamus
    Leitung("colli", "thal", "schnell",
            (Feld("profil", ORTE, "aktivitaet", "Klangprofil, Echos gehemmt"),
             Feld("einsatz", ORTE, "erregend", "erste Einsätze"),
             Feld("lautheit", 1, "aktivitaet", "Lautheit"),
             Feld("modulation", ORTE * 6, "aktivitaet", "Schwankungstempo der Hülle je Ort, 6 Bänder 2-64 Hz"),
             Feld("tonhoehe", 2, "physikalisch", "Grundton (alle 10 ms) und Klarheit", "Hz 70-600 oder leer / 0..1"),
             Feld("seite", 1, "physikalisch", "Richtung, leer bei 1 Mikrofon", "-1 links .. 1 rechts"))),
    Leitung("colli", "neben", "schnell",
            (Feld("einsatz", ORTE, "erregend", "Einsätze für den Knall"), Feld("lautheit", 1, "aktivitaet", "Lautheit"))),
    # Thalamus -> Rinde, Mandelkern
    Leitung("thal", "links", "schnell",
            (Feld("an_rinde", ORTE, "aktivitaet", "Klangprofil durch das Tor, Wiederholtes schwächer"),
             Feld("neuheit", 1, "aktivitaet", "wie neu das Gehörte gerade ist")),
            hinweis="mit der Hörrinde (Stufe 6) wird thal doppelt: thal__l>links, thal__r>rechtsr"),
    Leitung("thal", "rechtsr", "schnell",
            (Feld("an_rinde", ORTE, "aktivitaet", "Klangprofil durch das Tor, Wiederholtes schwächer"),
             Feld("neuheit", 1, "aktivitaet", "wie neu das Gehörte gerade ist"))),
    Leitung("neben", "mandel", "schnell",
            (Feld("schnellweg", 1, "erregend", "plötzlich, laut, breit: Meldung nach wenigen ms, unabhängig vom Tor"),)),
    # Rückmeldungen von oben
    Leitung("links", "thal", "mittel", (Feld("rinde_verstaerkung", ORTE, "stellend", "Rückmeldung Schicht 6 je Ort"),),
            rueck=True),
    Leitung("links", "colli", "mittel", (Feld("rinde_verstaerkung", ORTE, "stellend", "Rückbahn in den Hügel je Ort"),),
            rueck=True),
    Leitung("aufm", "rtn", "langsam", (Feld("aufmerksamkeit", 1, "stellend", "hinhören (2) oder abschirmen (0)"),),
            rueck=True),
    Leitung("hs_retik", "rtn", "langsam", (Feld("wach", 1, "stellend", "Wecksystem löst die Torschale: 1 wach, 0 Schlaf"),),
            rueck=True),
    Leitung("rtn", "thal", "schnell", (Feld("tor", 1, "stellend", "Tor fürs Hören enger oder weiter"),),
            rueck=True, intern=True),
    Leitung("colli", "hs_olivoc", "langsam",
            (Feld("aufmerksamkeit", 1, "stellend", "Rückbahn von oben: Ohr-Rückregler stärker beim Hinhören"),),
            rueck=True, steckplatz=True, hinweis="kommt von der Rinde über den Hügel (links>colli)"),
]

# Wo ein Rechenschritt die Leitung annimmt: Rechenschritt -> {"von>ziel.feld": Parameter oder "Rückgabe"}
ANNAHME = {
    "Mittelohr": {"mikro>aussen.ton": "y", "hs_facialis>si_ohrmuskeln.reflex": "reflex_oben",
                  "si_mittelohr>schnecke.schwingung": "Rückgabe"},
    "Innenohr": {"si_mittelohr>schnecke.schwingung": "y", "hs_olivoc>si_aeussere_hz.moc": "moc",
                 "si_innere_hz>nerv.haarzellen": "Rückgabe"},
    "Hoerfasern": {"si_innere_hz>nerv.haarzellen": "haarzellen", "nerv>kern.hoch": "Rückgabe",
                   "si_nerv_mittel>kern.mittel": "Rückgabe", "si_leise>kern.niedrig": "Rückgabe",
                   "nerv>hs_dcn.hoch": "Rückgabe", "si_leise>hs_dcn.niedrig": "Rückgabe"},
    "Schneckenkernzellen": {"nerv>kern.hoch": "fasern", "si_nerv_mittel>kern.mittel": "fasern",
                            "si_leise>kern.niedrig": "fasern", "nerv>hs_dcn.hoch": "fasern",
                            "si_leise>hs_dcn.niedrig": "fasern", "hs_trigsens>hs_dcn.eigenbewegung": "eigenbewegung",
                            "kern>olive.busch": "Rückgabe", "kern>hs_lemniscus.oktopus": "Rückgabe",
                            "kern>colli.stern": "Rückgabe", "kern>colli.lautheit": "Rückgabe",
                            "kern>colli.busch": "Rückgabe", "hs_dcn>colli.spindel": "Rückgabe"},
    "Olive": {"kern>olive.busch": "busch_links", "olive>colli.richtung": "Rückgabe",
              "hs_olivoc>si_aeussere_hz.moc": "moc_staerke", "hs_facialis>si_ohrmuskeln.reflex": "reflex_staerke",
              "colli>hs_olivoc.aufmerksamkeit": "aufmerksamkeit"},
    "Schleifenbahn": {"kern>hs_lemniscus.oktopus": "oktopus", "hs_lemniscus>colli.einsatz": "Rückgabe",
                      "hs_lemniscus>colli.hemmung": "Rückgabe"},
    "Huegel": {"kern>colli.stern": "stern", "kern>colli.busch": "busch", "kern>colli.lautheit": "lautheit",
               "hs_dcn>colli.spindel": "spindel", "olive>colli.richtung": "richtung",
               "hs_lemniscus>colli.einsatz": "einsatz", "hs_lemniscus>colli.hemmung": "hemmung",
               "links>colli.rinde_verstaerkung": "rinde_verstaerkung",
               **{f"colli>thal.{f}": "Rückgabe" for f in _ruf},
               "colli>neben.einsatz": "Rückgabe", "colli>neben.lautheit": "Rückgabe",
               "colli>hs_olivoc.aufmerksamkeit": "Rückgabe"},
    "Thalamus": {**{f"colli>thal.{f}": f for f in _ruf},
                 "colli>neben.einsatz": "einsatz", "colli>neben.lautheit": "lautheit",
                 "links>thal.rinde_verstaerkung": "rinde_verstaerkung", "aufm>rtn.aufmerksamkeit": "aufmerksamkeit",
                 "hs_retik>rtn.wach": "wach", "thal>links.an_rinde": "Rückgabe", "thal>links.neuheit": "Rückgabe",
                 "thal>rechtsr.an_rinde": "Rückgabe", "thal>rechtsr.neuheit": "Rückgabe",
                 "neben>mandel.schnellweg": "Rückgabe"},
}


def rechenschritt(teil):
    return TEILE[teil][1]


def ist_steckplatz(leitung):
    return leitung.steckplatz or TEILE[leitung.von][0] == "steckplatz"


def steckplatz_wert(leitung, feld_name, takte=1):
    """Was eine leere Leitung liefert: Ruhewert je Kanal und Takt plus Zeichen "leer"."""
    f = next(f for f in leitung.felder if f.name == feld_name)
    form = (takte,) if f.kanaele == 1 else (f.kanaele, takte)
    return {"wert": np.full(form, f.ruhewert, np.float32), "leer": True}


def finde(name):
    return next(l for l in LEITUNGEN if l.name == name)


def von(teil):
    return [l for l in LEITUNGEN if l.von == teil]


def nach(teil):
    return [l for l in LEITUNGEN if l.nach == teil]
