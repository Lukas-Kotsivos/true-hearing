"""Sich auf einen Sprecher einstellen und unsichere Wörter melden.

Wie Menschen das machen:
  - Ein seltsam ausgesprochener Laut wird neu geeicht, sobald das Wort ihn eindeutig macht. Nach etwa 15 solchen
    Beispielen sitzt das, gilt nur für diese Person und hält mindestens einen halben Tag (Norris, McQueen und Cutler
    2003; Eisner und McQueen 2006). An Akzent und Tempo gewöhnt man sich in etwa einer Minute (Xie u. a. 2018).
  - Gelernt wird nur, was von oben bestätigt ist (Wortwissen, Zusammenhang), nicht aus Lärm (Kraljic u. a. 2008).
  - Was unsicher bleibt, fragt man nach, und zwar so genau wie möglich: "Meinst du X?" statt "Wie bitte?"
    (Dingemanse u. a. 2015).

Nachbau: Der schnelle Erkenner hört zuerst, der genaue prüft nach (wie die spätere Neudeutung). Wo beide sich
unterscheiden, ist das Wort unsicher: es wird gemeldet, damit der Planer gezielt nachfragen kann. Hat der genaue
Erkenner dasselbe Wort bei derselben Person mehrmals berichtigt, übernimmt der schnelle Weg die Berichtigung sofort
(Sitzung: schnell; Sprecherprofil: bleibt über den Tag hinaus). Grenzen: Gelernt wird auf Wortebene, nicht auf
Lautebene; ein eigener Laut-Erkenner (geplant) kann das später feiner.
"""
import difflib
import json
import os
import re
import threading

KLEIN = {"der", "die", "das", "den", "dem", "des", "ein", "eine", "einen", "und", "oder", "ich", "du", "er", "sie",
         "es", "wir", "ihr", "ja", "nein", "so", "da", "zu", "in", "im", "an", "am", "auf", "mit", "von", "hab", "habe",
         "ist", "bin", "bist", "war", "mal", "noch", "doch", "auch", "nicht"}
AB_WIE_OFT = 2                      # so oft muss der genaue Erkenner dasselbe berichtigt haben


def _norm(w):
    return w.strip(".,!?;:\"'()…-").lower()


def unterschiede(schnell, genau):
    """Wörter, die der schnelle Erkenner anders gehört hat als der genaue: [{"wort", "vorschlag"}].
    Nur kurze Stellen (bis 3 Wörter) mit mindestens einem Inhaltswort; Satzzeichen und Groß/klein zählen nicht."""
    a = [w for w in (schnell or "").split() if _norm(w)]
    b = [w for w in (genau or "").split() if _norm(w)]
    sm = difflib.SequenceMatcher(a=[_norm(w) for w in a], b=[_norm(w) for w in b], autojunk=False)
    aus = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != "replace" or i2 - i1 > 3 or j2 - j1 > 3:
            continue
        von = " ".join(_norm(w) for w in a[i1:i2])
        zu = " ".join(w.strip(".,!?;:\"'()…") for w in b[j1:j2])
        if re.sub(r"[\s-]", "", von) == re.sub(r"[\s-]", "", zu.lower()):
            continue                                              # nur anders getrennt ("Hey du" / "Heydu")
        if all(_norm(w) in KLEIN for w in a[i1:i2] + b[j1:j2]):
            continue                                              # "hab"/"habe": kein Grund nachzufragen
        aus.append({"wort": von, "vorschlag": zu})
    return aus


def _sicherer_name(name):
    return re.sub(r"[^a-z0-9äöüß_-]", "", (name or "").lower())[:40]


class SprecherAnpassung:
    """Berichtigungen je Person. ordner=None: nur für diese Sitzung."""

    def __init__(self, name, ordner=None):
        self.name = _sicherer_name(name)
        self.pfad = os.path.join(ordner, self.name + ".json") if ordner and self.name else None
        self.paare = {}
        self.sperre = threading.Lock()
        if self.pfad and os.path.exists(self.pfad):
            try:
                with open(self.pfad, encoding="utf-8") as f:
                    self.paare = json.load(f).get("paare", {})
            except (OSError, ValueError):
                self.paare = {}

    def lernen(self, unterschiede_liste, gewicht=1):
        """gewicht: wie viel eine Berichtigung zählt. Vom genauen Erkenner 1 (erst nach AB_WIE_OFT gleichen gilt
        sie), von der Person selbst AB_WIE_OFT: eine ausdrückliche Rückmeldung wirkt sofort, wie beim Menschen,
        dem jemand sagt "nein, ich meinte ..."."""
        with self.sperre:
            for u in unterschiede_liste:
                if len(u["wort"].split()) > 2:
                    continue
                k = u["wort"] + "|" + u["vorschlag"]
                self.paare[k] = self.paare.get(k, 0) + gewicht
            if self.pfad:
                os.makedirs(os.path.dirname(self.pfad), exist_ok=True)
                tmp = self.pfad + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump({"name": self.name, "paare": self.paare}, f, ensure_ascii=False, indent=1)
                os.replace(tmp, self.pfad)

    def regeln(self):
        with self.sperre:
            r = {}
            for k, n in self.paare.items():
                von, zu = k.split("|", 1)
                if n >= AB_WIE_OFT and n > r.get(von, ("", 0))[1]:
                    r[von] = (zu, n)
            return {v: z for v, (z, _) in r.items()}

    def anwenden(self, text):
        """-> (text, angewandt). Ersetzt gelernte Fehlhörungen in einem Text des schnellen Erkenners."""
        regeln = self.regeln()
        if not regeln or not text:
            return text, []
        woerter = text.split()
        angewandt = []
        i = 0
        while i < len(woerter):
            for n in (2, 1):
                stueck = " ".join(_norm(w) for w in woerter[i:i + n])
                if len(woerter[i:i + n]) == n and stueck in regeln:
                    ende = woerter[i + n - 1]
                    zeichen = ende[len(ende.rstrip(".,!?;:")):]
                    woerter[i:i + n] = [regeln[stueck] + zeichen]
                    angewandt.append({"von": stueck, "zu": regeln[stueck]})
                    break
            i += 1
        return " ".join(woerter), angewandt
