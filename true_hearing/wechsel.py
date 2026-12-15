"""Sprecherwechsel: wann bin ich dran? (Startsignal wie im Gehirn)

Menschen antworten im Mittel 0,1 bis 0,3 s nach dem Ende des anderen (Stivers u. a. 2009; deutsch etwa 0,15 bis
0,27 s, Xia 2023). Das geht nur, weil zwei Dinge getrennt laufen:
  - WAS: die Antwort wird schon während des Zuhörens geplant, etwa 0,5 s nachdem der Sinn klar ist
    (Stirnhirn links, Broca-Gebiet hinten; Bögels u. a. 2015, Castellucci u. a. 2022). Das macht der Planer
    (Sprachmodell) ab der Meldung "sinn_klar".
  - WANN: das Startsignal kommt erst am Ende, vor allem aus dem Ton (Barthel u. a. 2017, Bögels und Torreira 2015).
    Mehrere Hinweise zählen zusammen; je mehr, desto eher übernimmt der Hörer (Gravano und Hirschberg 2011).

Hinweise auf "fertig": Grenzton fällt oder steigt (Frage), letzte Silbe gedehnt, Stimme wird leiser, der Satz ist
nach dem Wortlaut zu, und die nächste Silbe bleibt aus, obwohl sie nach dem eigenen Takt des Sprechers fällig wäre
(Gleichtakt-Gedanke, Wilson und Wilson 2005; Takt ist nicht fest, er wird laufend mitgelernt).
Hinweise auf "ich rede noch": Ton bleibt schwebend, "äh"/"ähm", Satz offen ("und", "weil" ...).
Daraus entsteht "los" (mit Sicherheit 0 bis 1) oder "halten" (mit Grund).

Zeitbezug: alles in gehörter Zeit (Sekunden seit Beginn), Rahmen zu 10 ms.
"""

HALTE_WOERTER = {"äh", "ähm", "öhm", "hm", "ehm", "em", "uh", "um", "also"}


class Wechsel:
    def __init__(self, melden, grenzton, wortlage, punkte_schnell=3, punkte_mittel=2):
        """melden(dict); grenzton() -> "fallend"/"steigend"/"schwebend"/"unklar" für den eben verklungenen Ton;
        wortlage() -> (woerter, vollstaendig): bisher erkannte Wörter und ob das Wortfeld das Verstummen schon
        gehört hat."""
        self.melden, self.grenzton, self.wortlage = melden, grenzton, wortlage
        self.punkte_schnell, self.punkte_mittel = punkte_schnell, punkte_mittel
        self.takt = 0.2                       # Abstand der Silbenkerne, lernt mit (schnell/langsam)
        self.kerne = []
        self.laute = []                       # (zeit, dB) lauter Rahmen, letzte 3 s
        self.laut_ende = 0.0
        self.stille_seit = None
        self.bewertet = None
        self.los = False
        self.los_zeit = -10.0
        self.gehalten = False

    # ---------- Eingang je Rahmen ----------
    def kern(self, zeit):
        if self.kerne:
            d = zeit - self.kerne[-1]
            if 0.08 <= d <= 0.6:
                self.takt = 0.85 * self.takt + 0.15 * d
        self.kerne = (self.kerne + [zeit])[-40:]

    def rahmen(self, zeit, laut, db):
        if laut:
            self.laute.append((zeit, db))
            if len(self.laute) > 300:
                del self.laute[:-300]
            self.laut_ende = zeit
            self.stille_seit = None
            self.bewertet = None
            self.gehalten = False
            return
        if not self.laute or self.laut_ende <= 0:
            return
        if self.stille_seit is None:
            self.stille_seit = zeit
        stille = zeit - self.laut_ende
        if self.los or stille < 0.03:
            return
        if self.bewertet is None:
            self.bewertet = self._ton_hinweise()
        self._entscheiden(stille)

    def neuer_beitrag(self):
        """Nach dem Ende des Redebeitrags: Startsignal wieder scharf machen."""
        self.los = False
        self.gehalten = False
        self.laute = self.laute[-50:]

    # ---------- Bewertung ----------
    def _ton_hinweise(self):
        h = {}
        ton = self.grenzton()
        h["ton"] = ton
        h["ton_zu"] = ton in ("fallend", "steigend")
        h["ton_offen"] = ton == "schwebend"
        # Dehnung: vom letzten Silbenkern bis zum Verstummen, gemessen am eigenen Takt (normal etwa ein halber Takt)
        letzter = self.kerne[-1] if self.kerne else self.laut_ende
        h["gedehnt"] = (self.laut_ende - letzter) > 0.75 * self.takt
        # leiser: letzte 0,25 s gegen den Redebeitrag
        dbs = [d for t, d in self.laute if t >= self.laut_ende - 3.0]
        schluss = [d for t, d in self.laute if t >= self.laut_ende - 0.25]
        if len(dbs) > 30 and schluss:
            dbs_s = sorted(dbs)
            h["leiser"] = (sum(schluss) / len(schluss)) < dbs_s[len(dbs_s) // 2] - 2.0
        else:
            h["leiser"] = False
        return h

    def _wort_hinweise(self):
        woerter, vollstaendig = self.wortlage()
        roh = woerter[-1] if woerter else ""
        w = [x.strip(".,!?;:\"'").lower() for x in woerter if x.strip(".,!?;:\"'")]
        letztes = w[-1] if w else ""
        from .strom import OFFENE_ENDEN
        halte = letztes in HALTE_WOERTER
        komma = roh.endswith((",", ";", ":", "-"))
        punkt = roh.endswith((".", "?", "!"))
        satz_zu = bool(w) and letztes not in OFFENE_ENDEN and not halte and not komma
        satz_offen = bool(w) and (letztes in OFFENE_ENDEN or halte or komma)
        return {"satz_zu": satz_zu and vollstaendig, "satz_offen": satz_offen and vollstaendig,
                "aeh": halte and vollstaendig, "punkt": punkt and vollstaendig, "woerter_aktuell": vollstaendig,
                "letzte_woerter": " ".join(woerter[-3:])}

    def _entscheiden(self, stille):
        h = dict(self.bewertet)
        h.update(self._wort_hinweise())
        ausgeblieben = stille > 1.5 * self.takt + 0.03
        h["silbe_ausgeblieben"] = ausgeblieben
        punkte = sum(bool(h[k]) for k in ("ton_zu", "gedehnt", "leiser", "satz_zu", "silbe_ausgeblieben"))
        halte = [k for k in ("ton_offen", "satz_offen", "aeh") if h.get(k)]
        if halte:
            punkte -= len(halte)
            if not self.gehalten and ausgeblieben:
                self.gehalten = True
                self.melden({"art": "halten", "gruende": halte, "nach_pause_s": round(stille, 2)})
        if (ausgeblieben and punkte >= self.punkte_schnell) or \
                (stille >= 0.35 and punkte >= self.punkte_mittel) or \
                (stille >= 0.7 and punkte >= 1 and not halte):
            self.los = True
            self.los_zeit = self.laut_ende + stille
            self.melden({"art": "los", "sicherheit": round(max(0.0, min(1.0, punkte / 5)), 2),
                         "nach_pause_s": round(stille, 2), "takt_s": round(self.takt, 3),
                         "hinweise": [k for k in ("ton_zu", "gedehnt", "leiser", "satz_zu", "silbe_ausgeblieben")
                                      if h[k]], "grenzton": h["ton"]})
