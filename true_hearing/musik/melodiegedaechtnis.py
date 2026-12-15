"""Melodie-Gedächtnis (Musikgedächtnis im vorderen Schläfenlappen, gespeist von der rechten Hörrinde).

Wie im Gehirn wird eine Melodie nicht als feste Töne gespeichert, sondern als FORM:
  * Schritte zwischen den Tönen in Halbtönen (Intervalle) -> egal in welcher Tonart gesummt wird
  * Kontur (hoch, runter, gleich) -> trägt, auch wenn die Schritte ungenau getroffen werden
  * Längenverhältnis aufeinanderfolgender Töne (Rhythmus) -> egal wie schnell
Wiedererkennen: die gehörte Form wird gegen jede gespeicherte Form an jeder Stelle verglichen (lokale Ausrichtung,
Smith-Waterman), auch wenn ein Ton fehlt oder einer zu viel ist. Schon wenige Töne reichen.
Danach Erwartung: welche Schritte als Nächstes kommen müssten (das "Einrasten").
Text (linke Seite, Wortfeld) kann dazukommen: Wörter des Liedtexts stärken das Erkennen; bei Summen fehlt er einfach.
"""
import json
import os

import numpy as np

from .bekannte_lieder import LIEDER


def form_aus_noten(noten, dauer):
    """noten: Tonhöhen (Halbtöne, auch Kommazahlen), dauer: Abstand zum nächsten Einsatz (beliebige Einheit)."""
    n = np.asarray(noten, dtype=float)
    d = np.maximum(np.asarray(dauer, dtype=float), 1e-3)
    if n.size < 2:
        return {"schritte": [], "rhythmus": []}
    schritte = np.diff(n)
    rhythmus = np.log2(d[1:] / d[:-1])
    return {"schritte": schritte.round(2).tolist(), "rhythmus": rhythmus.round(3).tolist()}


def _woerter(text):
    import re
    return set(re.findall(r"[a-zäöüß]+", (text or "").lower()))


class Melodiegedaechtnis:
    LUECKE = -0.7          # ein Ton zu viel oder zu wenig
    SCHWELLE = 0.5         # ab hier "erkannt"
    ABSTAND = 0.08         # so viel besser als das zweitbeste
    GLEICH_WERT = 1.0      # Gewicht einer Tonwiederholung (gemessen: abwerten schadet)
    TON_TOLERANZ = 1.25
    RHYTHMUS_ANTEIL = 0.4
    MIN_TOENE = 6          # vorher nur Vermutung (wie beim Menschen: erst nach ein paar Tönen)

    def __init__(self, pfad=None, startwissen=True):
        self.pfad = pfad
        self.lieder = {}
        if startwissen:
            for name, l in LIEDER.items():
                self.lieder[name] = {**form_aus_noten(l["noten"], l["dauer"]), "text": l.get("text", ""), "herkunft": "startwissen"}
        if pfad and os.path.exists(pfad):
            with open(pfad, encoding="utf-8") as f:
                self.lieder.update(json.load(f))

    def speichern(self):
        if self.pfad:
            eigene = {k: v for k, v in self.lieder.items() if v.get("herkunft") != "startwissen"}
            os.makedirs(os.path.dirname(self.pfad) or ".", exist_ok=True)
            with open(self.pfad, "w", encoding="utf-8") as f:
                json.dump(eigene, f, ensure_ascii=False, indent=1)

    @staticmethod
    def form_aus_rinde(melodie):
        """Noten der rechten Hörrinde ({'noten': [{'halbton','start_s','dauer_s'}]}) -> Form."""
        noten = melodie.get("noten", [])
        if len(noten) < 2:
            return {"schritte": [], "rhythmus": []}
        h = [x["halbton"] for x in noten]
        starts = [x["start_s"] for x in noten]
        ioi = list(np.diff(starts)) + [noten[-1]["dauer_s"]]
        return form_aus_noten(h, ioi)

    def lernen(self, name, form, text=""):
        self.lieder[name] = {"schritte": list(form["schritte"]), "rhythmus": list(form["rhythmus"]), "text": text or "",
                             "herkunft": "gelernt"}
        self.speichern()

    def _treffer(self, a, b, ra, rb):
        """Ähnlichkeit zweier Schritte: Tonschritt (genau oder wenigstens gleiche Richtung) und Rhythmus."""
        fehler = abs(a - b)
        ton = 1.0 - fehler / self.TON_TOLERANZ                      # bis knapp 1 Halbton daneben noch positiv
        if np.sign(round(a)) != np.sign(round(b)):
            ton -= 0.5                                              # falsche Richtung: Kontur verletzt
        ryth = 1.0 - min(1.0, abs(ra - rb) / 1.2)
        wert = float(np.clip((1 - self.RHYTHMUS_ANTEIL) * ton + self.RHYTHMUS_ANTEIL * ryth, -1.0, 1.0))
        if wert > 0 and round(b) == 0:
            wert *= self.GLEICH_WERT                                # Tonwiederholung sagt wenig über das Lied
        return wert

    def _ausrichten(self, q, qr, s, sr):
        """Lokale Ausrichtung -> (beste Summe, Endstelle im Lied, Anzahl ausgerichteter Schritte)."""
        n, m = len(q), len(s)
        H = np.zeros((n + 1, m + 1))
        best, ende = 0.0, 0
        for i in range(1, n + 1):
            for j in range(1, m + 1):
                v = max(0.0, H[i - 1, j - 1] + self._treffer(q[i - 1], s[j - 1], qr[i - 1], sr[j - 1]),
                        H[i - 1, j] + self.LUECKE, H[i, j - 1] + self.LUECKE)
                H[i, j] = v
                if v > best:
                    best, ende = v, j
        return best, ende

    def erkennen(self, form, text=None, anzahl=3):
        q, qr = form["schritte"], form["rhythmus"]
        woerter = _woerter(text)
        aus = []
        for name, l in self.lieder.items():
            s, sr = l["schritte"], l["rhythmus"]
            if len(q) >= 2 and s:
                roh, ende = self._ausrichten(q, qr, s, sr)
                melodie = roh / max(4, len(q))                      # je gehörtem Schritt; kurze Anfragen gedämpft
            else:
                melodie, ende = 0.0, 0
            liedwoerter = _woerter(l.get("text"))
            textwert = len(woerter & liedwoerter) / max(1, min(len(woerter), 12)) if woerter and liedwoerter else None
            if textwert is None:
                gesamt = melodie
            elif len(q) >= 3:
                gesamt = 0.7 * melodie + 0.3 * textwert            # gesungen: beide Hälften zusammen
            else:
                gesamt = 0.8 * textwert                             # nur gesprochen: Text allein, etwas vorsichtiger
            aus.append({"lied": name, "wert": round(float(gesamt), 3), "melodie": round(float(melodie), 3),
                        "text": None if textwert is None else round(float(textwert), 3), "stelle": int(ende)})
        aus.sort(key=lambda x: -x["wert"])
        bestes = aus[0] if aus else None
        zweit = aus[1]["wert"] if len(aus) > 1 else 0.0
        genug = len(q) + 1 >= self.MIN_TOENE or (bestes and bestes.get("text") or 0) >= 0.5
        erkannt = bool(bestes and genug and bestes["wert"] >= self.SCHWELLE and bestes["wert"] - zweit >= self.ABSTAND)
        erwartung = []
        if erkannt:
            s = self.lieder[bestes["lied"]]["schritte"]
            erwartung = s[bestes["stelle"]: bestes["stelle"] + 4]
        vermutung = bestes["lied"] if bestes and bestes["wert"] >= 0.35 and bestes["wert"] - zweit >= 0.03 else None
        return {"erkannt": bestes["lied"] if erkannt else None, "vermutung": vermutung, "sicher": bestes["wert"] if bestes else 0.0,
                "kandidaten": aus[:anzahl], "erwartung_schritte": erwartung, "toene_gehoert": len(q) + 1 if q else 0}
