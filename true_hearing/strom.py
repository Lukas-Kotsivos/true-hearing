"""Fortlaufendes Hören: verstehen, während gesprochen wird (wie das Gehirn).

Das Gehirn wartet nicht auf das Satzende. Es erkennt Wörter im Silbentakt, sobald sie eindeutig sind
(Kohorten-Modell, Marslen-Wilson; Gwilliams 2022: Laute werden 50 bis 300 ms nach Beginn ausgelesen),
schließt an Phrasengrenzen ab (Pause ab etwa 200 ms oder Grenzton, Yi u. a. 2019), sagt das Ende des
Redebeitrags aus Wortlaut und Tonfall voraus (Magyari 2014, Bögels 2015) und deutet später neu, wenn die
schnelle erste Lesart falsch war (P600).

Nachbau der Funktion:
  - Takt: Silbenkerne werden fortlaufend erkannt; jeder neue Kern stößt das Wortfeld an. Der Takt folgt also
    dem Sprecher (schnell gesprochen: öfter, langsam: seltener), er ist kein festes Raster. Läuft die vorige
    Erkennung noch, fällt der Anstoß aus (wie ein verpasster Theta-Zyklus).
  - Kohorte: ein Wort gilt als erkannt, wenn es in zwei Anstößen hintereinander gleich bleibt.
  - Phrase: nach einer Pause wird der Abschnitt abgeschlossen; die genauere, langsamere Erkennung prüft ihn
    im Hintergrund nach (schnell zuerst, Reparatur später).
  - Ende-Vorhersage: rechte Hälfte (Tonhöhe am Phrasenende) und linke Hälfte (ist der Satz grammatisch zu Ende?)
    zusammen. Beide sagen Ende: nach kurzer Pause abgeben; sonst länger warten.

Benutzung:
    s = HoerStrom(schnell=wortfeld_schnell, genau=wortfeld_genau, melden=print)
    for stueck in mikrofon():  # float32, 16 kHz, beliebig kleine Stücke
        s.hinein(stueck)
    s.schluss()
Meldungen (dict mit "art"): wort, teil, phrase, phrase_ergaenzt, nachgeprueft, ende_erwartet, ende, ende_ergaenzt
(ein spätes Wort nach dem Ende), weiter (doch nicht zu Ende), sinn_klar (ab hier kann die Antwort geplant werden),
bereit (Ton sagt Ende: Antwort bereitlegen), gefuehl {valenz, erregung, bestimmtheit} je 0 bis 1 kurz nach "ende" (Tonfall, siehe gefuehlston.py),
eigen (das Gehörte war Animas eigenes Echo: passt zum Text, den Anima gerade sagt, oder zum eigenen Stimmabdruck; kein "ende"),
"ende" trägt "quelle": "aussen" und "angesprochen" {wert, stufe an_mich|unklar|nicht_an_mich, gruende} (adressat.py),
sprecher (wer die Phrase gesprochen hat, Stimmabdruck, mit "sicher"; "ende" trägt "sprecher"/"sprecher_sicher",
rechnet der Abdruck noch, "sprecher_folgt" und danach "sprecher" mit "nachtrag": True).
ende/ende_ergaenzt tragen bei Versprechern "bereinigt", "korrekturen" und "fueller" (siehe reparatur.py).
los (Ton und Wortlaut: jetzt antworten, siehe wechsel.py), dazwischen / rueckmeldung (während Anima spricht,
siehe selbst_spricht), halten (Pause, aber er redet noch), ueberlastet (das Wortfeld kommt nicht hinterher, Text kommt später;
"ende" trägt dann "ueberlastet": true, wenn der Text fehlt).
"""
import threading
import time

import numpy as np

from .hirnstamm import Colliculus
from .ohr import Schnecke
from .signal import RATE, halbtoene
from .anpassung import unterschiede
from .reparatur import bereinigen
from .wechsel import Wechsel

RAHMEN = 160                      # 10 ms
ECHO_MAX = 300                    # Echo darf bis 3 s nach dem gemeldeten Abspielbeginn kommen
ECHO_VOR = 250                    # ... oder bis 2,5 s davor (Uhren laufen auseinander, Pakete spät gemeldet)
ECHO_FENSTER = 400                # so viele Rahmen (4 s) dienen zum Einmessen
STIMMHAFT_FLACH = 0.3             # Spektrum flacher als das: rauschhaft (Husten, Räuspern, Zischlaut), keine Stimme
OFFENE_ENDEN = {"und", "oder", "aber", "weil", "dass", "wenn", "der", "die", "das", "den", "dem", "des", "ein", "eine",
                "einen", "einem", "einer", "mit", "für", "von", "zu", "zum", "zur", "in", "im", "an", "auf", "bei",
                "ich", "du", "er", "sie", "es", "wir", "ihr", "mein", "dein", "sein", "also", "ähm", "äh", "hm",
                "denn", "als", "wie", "ob", "nach", "vor", "über", "unter", "durch", "gegen", "ohne", "um", "so",
                "and", "or", "but", "the", "a", "to", "of", "because"}


def _woerter(t):
    return [w for w in (t or "").split() if w.strip(".,!?;:\"'")]


def _rein(w):
    return w.strip(".,!?;:\"'").lower()


def _reparatur(m, mit_zoegern=None):
    """Versprecher im Redebeitrag: bereinigte Fassung und Korrekturen dazulegen; "text" bleibt wörtlich."""
    b, k, f = bereinigen(mit_zoegern(m.get("text", "")) if mit_zoegern else m.get("text", ""))
    if k or f:
        m["bereinigt"], m["korrekturen"], m["fueller"] = b, k, f
    return m


_FENSTER = np.hanning(2 * RAHMEN).astype(np.float32)
_KANTEN = np.unique(np.geomspace(4, 80, 13).astype(int))           # 250 Hz bis 5 kHz, Bänder wie im Ohr breiter


class HoerStrom:
    def __init__(self, schnell=None, genau=None, melden=None, rate=RATE, pause_phrase_s=0.25, ende_sicher_s=0.35,
                 ende_unsicher_s=0.9, min_abstand_s=0.12, max_ohne_anstoss_s=0.45, uhr=time.monotonic,
                 hintergrund=True, strom=None, anpassung=None, stimmen=None, anpassung_ordner=None, gefuehl=None,
                 lernstoff=None):
        """schnell: Satz-Erkenner callable(ton, rate) -> Text, wird im Silbentakt angestoßen.
        strom: statt dessen ein fortlaufendes Wortfeld, callable(melden) -> Objekt mit hinein(), schluss(),
        gehoert_bis und verzoegerung_ms (z. B. wortfeld_strom.WortStrom). Es hört jeden Laut einmal mit."""
        self.lernstoff = lernstoff                  # callable(ton, text): gehörte Sätze mit Wortlaut, Lernstoff der Hörrinde
        if schnell is None and strom is None:
            raise ValueError("schnell oder strom angeben")
        self.schnell, self.genau, self.strom_fabrik = schnell, genau, strom
        self.anpassung = anpassung                  # anpassung.SprecherAnpassung der Person, die spricht
        self.anpassung_fest = anpassung is not None
        self.stimmen = stimmen                      # (stimmen.Abdruck, stimmen.Stimmen) oder None
        self.gefuehl = gefuehl                      # callable(ton, rate) -> {"valenz", "erregung", "bestimmtheit"}
        self.anpassung_ordner = anpassung_ordner
        self.gewoehnung = self._gewoehnung_laden()  # name -> wie oft diese Person mit Anima redet (gelernt aus Hinweisen)
        self.pegel_je = {}                          # name -> Lautstärke ihrer letzten Phrasen (über dem Grundrauschen)
        self._anpassungen = {}
        self.melden = melden or (lambda m: None)
        self.rate = rate
        self.pause_phrase_s, self.ende_sicher_s, self.ende_unsicher_s = pause_phrase_s, ende_sicher_s, ende_unsicher_s
        self.min_abstand_s, self.max_ohne_anstoss_s = min_abstand_s, max_ohne_anstoss_s
        self.uhr = uhr
        self.hintergrund = hintergrund
        self.coll = Colliculus(rate)
        self.schnecke = Schnecke(rate=rate)
        self.zuruecksetzen()

    # ---------- Zustand ----------
    def zuruecksetzen(self):
        self.phrase = np.zeros(0, np.float32)       # Ton der laufenden Phrase
        self.rest = np.zeros(0, np.float32)         # noch nicht zu 10-ms-Rahmen verarbeitet
        self.pegel = []                             # log-Energie je Rahmen (laufende Phrase)
        self.zeit_s = 0.0                           # gehörte Zeit insgesamt
        self.boden = None                           # Grundrauschen (dB), lernt mit
        self.spricht = False
        self.stille_s = 0.0
        self.letzter_kern = -1.0
        self.letzter_anstoss = -1.0
        self.hypo_alt, self.hypo = [], []
        self.erkannt = 0                            # so viele Wörter der Phrase sind fest
        self.besetzt = False
        self.phrasen = []                           # fertige Phrasen-Texte des Redebeitrags
        self.geprueft = set()                       # davon schon genau nachgeprüft
        self.ende_gemeldet = False
        self.ende_zeit = -10.0
        self.letztes_ende = ""
        self.t_sent = None                          # Uhrzeit des letzten Anstoßes (Messung)
        self.anstoesse = 0
        self.letzte_phrase_ende = None
        self.laut_bis = 0                           # Phrasen-Länge beim letzten lauten Rahmen
        self.hypo_bis = -1                          # Phrasen-Länge, die die letzte Erkennung gehört hat
        self.hypo_text = ""
        self.ws_alt = None                          # schlafen gelegtes Wortfeld (meldet noch Nachzügler)
        self.ws = None                              # laufendes fortlaufendes Wortfeld (hört durchgehend mit)
        self.ws_woerter = []                        # fertige Wörter des laufenden Redebeitrags
        self.ws_alle_n = 0                          # so viele Wörter hat das Wortfeld insgesamt geliefert
        self.beitrag_start = 0                      # ab diesem Wort beginnt der laufende Redebeitrag
        self.ws_offen = ""                          # noch nicht fertiges letztes Wort
        self.ws_text = ""                           # alles Erkannte des Redebeitrags
        self.ws_phrasen_bis = 0                     # so viele Wörter gehörten zu früheren Phrasen
        self.offen_seit = 0.0                       # seit wann (gehörte Zeit) es unverändert ist
        self.vorlauf = []                           # letzte 200 ms vor dem Sprechbeginn
        self.laut_ende_s = 0.0
        self.ws_start = 0.0
        self.letztes_ende_roh = ""
        self.sprecher = None                        # wer zuletzt sicher erkannt gesprochen hat (Stimmabdruck)
        self.eigen_text = ""                        # was Anima gerade sagt (Efferenzkopie der Sprechseite)
        self.eigen_bis = -1.0                       # bis wann Gehörtes noch Animas Nachhall sein kann
        self.frage_zeit = None                      # wann Anima zuletzt mit einer Frage aufgehört hat
        self.blick = None                           # (auf_mich, zeit) von der Kamera, sobald es eine gibt
        self.stimmen_zeit = {}                      # name -> zuletzt gehört (zählt Menschen im Raum)
        self.partner = None                         # mit wem Anima zuletzt gesprochen hat
        self.beitrag_beginn = None                  # wann der laufende Redebeitrag anfing
        self.beitrag_pegel = {}                     # beitrag -> Lautstärken seiner Phrasen
        self.eigen_beitraege = set()                # Redebeiträge, die Animas eigenes Echo waren
        self.neu_im_beitrag = {}                    # beitrag -> Stimmen, die dort zum ersten Mal auftauchten
        self.letzte_enden = []                      # [(zeit, sprecher, text, stufe)] der letzten Redebeiträge
        self.beitrag_zahl = 0                       # laufende Nummer des Redebeitrags (steigt mit jedem "ende")
        self.sprecher_je_beitrag = {}               # beitrag -> (name, aehnlichkeit, sicher), beste Phrase
        self.sprecher_offen = {}                    # beitrag -> so viele Stimmabdrücke laufen noch
        self.beitrag_ton = []                       # Ton aller Phrasen des laufenden Redebeitrags
        self.ueberlast_gemeldet = False
        self.sinn_n = 0                             # bei so vielen festen Wörtern kam zuletzt "sinn_klar"
        self.spektrum_alt = None                    # für das Zögern-Erkennen ("äh": gleichbleibender Klang)
        self.ruhig_s, self.ruhig_start = 0.0, 0.0
        self.zoegern = []                           # [start, ende, wortstelle] im laufenden Redebeitrag
        self.letzter_rahmen = np.zeros(RAHMEN, np.float32)
        self.rahmen_stimmhaft = False               # hat der letzte Rahmen Obertöne (Stimme)?
        self.weiter_offen = None                    # "weiter" wartet auf Stimme (kein Husten)
        self.phrase_stimmhaft = 0                   # so viele stimmhafte Rahmen in der laufenden Phrase
        self.selbst = False                         # Anima spricht gerade selbst
        self.ueber_seit, self.ueber_laut, self.ueber_still = None, 0.0, 0.0
        self.dazwischen_gemeldet = False
        self.ref_db, self.ref_ab = None, 0.0                 # abgespielter eigener Ton (Rahmen-Lautstärke)
        self.echo_mic, self.echo_ref, self.echo_d, self.echo_g = [], [], None, None
        self.echo_sicher = False                            # Verzögerung in DIESER Äußerung bestätigt?
        self.ueber_rausch = 0.0                             # laut, aber rauschhaft (Husten) im laufenden Stück
        self.ende_geprueft = False                          # Wortlaut des letzten Endes genau nachgeprüft
        self.ende_eigen = False                             # letzter Redebeitrag war Animas eigenes Echo
        self.wechsel = Wechsel(self.melden, lambda: self._grenzton(self.phrase), self._wortlage)

    # ---------- Eingang ----------
    def hinein(self, stueck):
        x = np.asarray(stueck, np.float32).ravel()
        self._wand = None                                        # während der Verarbeitung keine Zwischenuhr
        self.rest = np.concatenate([self.rest, x])
        n = len(self.rest) // RAHMEN
        if n == 0:
            return
        rahmen, self.rest = self.rest[: n * RAHMEN].reshape(n, RAHMEN), self.rest[n * RAHMEN:]
        for r in rahmen:
            self._rahmen(r)
        self._wand = (time.monotonic(), self.zeit_s + len(self.rest) / self.rate)

    def _rahmen(self, r):
        self.zeit_s += RAHMEN / self.rate
        if self.ws is not None:
            self.ws.hinein(r)
        elif self.strom_fabrik is not None:
            self.vorlauf = (self.vorlauf + [r])[-20:]
        betont = np.diff(r, prepend=r[:1])                       # grobe Höhenbetonung: Sprachband vor Brummen
        db = 10 * np.log10(np.mean(betont ** 2) + 1e-10)
        if self.boden is None:
            self.boden = db
        self.boden = min(db, self.boden + 0.02) if db > self.boden else 0.9 * self.boden + 0.1 * db
        laut = db > self.boden + 12
        self._zoegern_pruefen(r, laut)
        self.wechsel.rahmen(self.zeit_s, laut, db)
        if self.selbst:
            self._ueberlappung(db)
        if laut and self.weiter_offen and self.phrase_stimmhaft >= 5:
            self.melden(self.weiter_offen)
            self.weiter_offen = None
        if laut:
            self.phrase = np.concatenate([self.phrase, r])
            self.pegel.append(db)
            self.laut_bis = len(self.phrase)
            self.laut_ende_s = self.zeit_s
            self.stille_s = 0.0
            if self.strom_fabrik is not None and self.ws is None:
                self.ws = self.strom_fabrik(self._ws_melden)
                self.ws_start = self.zeit_s - RAHMEN / self.rate * (len(self.vorlauf) + 1)   # Zeitbezug des Wortfelds
                self.ws_woerter, self.ws_alle_n, self.beitrag_start = [], 0, 0
                self.ws_text, self.ws_offen, self.ws_phrasen_bis = "", "", 0
                for v in self.vorlauf:
                    self.ws.hinein(v)
            if not self.spricht:
                self.spricht = True
                if self.beitrag_beginn is None:
                    self.beitrag_beginn = self.zeit_s
                if self.ende_gemeldet and self.ws is not None:
                    # neuer Redebeitrag: Wörter ab hier gehören zu ihm
                    self.beitrag_start = self.ws_alle_n
                    self.ws_woerter, self.ws_text, self.ws_offen, self.ws_phrasen_bis = [], "", "", 0
                # "weiter" erst, wenn Stimme kommt (5 stimmhafte Rahmen): ein Husten soll keine Antwort verwerfen
                if self.ende_gemeldet and self.zeit_s - self.ende_zeit < 3.0:
                    # Er redet doch weiter: wer schon antworten wollte, hält inne (Sprecherwechsel-Reparatur)
                    self.weiter_offen = {"art": "weiter", "nach_ende_s": round(self.zeit_s - self.ende_zeit, 2)}
                elif self.wechsel.los and self.zeit_s - self.wechsel.los_zeit < 3.0:
                    self.weiter_offen = {"art": "weiter", "nach_los_s": round(self.zeit_s - self.wechsel.los_zeit, 2)}
                elif self.wechsel.bereit:
                    self.weiter_offen = {"art": "weiter", "nach_bereit": True}   # bereitgelegte Antwort verwerfen
                if self.ende_gemeldet:
                    self.sinn_n = 0
                    self.zoegern = []
                if self.wechsel.los or self.ende_gemeldet:
                    self.wechsel.neuer_beitrag()
                self.ende_gemeldet = False
            self._kern_pruefen()
        elif self.spricht:
            self.stille_s += RAHMEN / self.rate
            if self.stille_s <= 0.12:                            # kurze Lücken gehören zur Phrase (Verschlusslaute)
                self.phrase = np.concatenate([self.phrase, r])
                self.pegel.append(db)
            if self.ws is not None:
                # fortlaufend: Phrase zu, sobald das Wortfeld das Verstummen auch gehört hat
                durch = self._ws_bis() >= self.laut_ende_s + self.ws.verzoegerung_ms / 1000 - 0.05
                if self.stille_s >= self.pause_phrase_s and (durch or self.stille_s >= self.pause_phrase_s + 0.6):
                    self._phrase_abschliessen()
                return
            if self.stille_s >= 0.05 and self.hypo_bis < self.laut_bis and not self.besetzt:
                self._anstossen()                                # Verstummen stößt an (Hörrinde meldet auch das Ende)
            if self.stille_s >= self.pause_phrase_s and len(self.phrase) > 0:
                self._phrase_abschliessen()
        else:
            self.stille_s += RAHMEN / self.rate
            if self.phrasen and not self.ende_gemeldet:
                self._ende_pruefen()
            elif self.ws is not None and self.stille_s > 5.0:
                ws, self.ws = self.ws, None                      # lange Stille: Wortfeld schlafen legen (spart Rechenzeit)
                self.ws_alt = ws
                threading.Thread(target=ws.schluss, daemon=True).start()

    def _ws_melden(self, m):
        """Fortlaufendes Wortfeld meldet neuen Text des Redebeitrags. Der Text gehört dem ganzen Redebeitrag;
        Phrasen dienen nur dem Tonfall und der Zeit (das Wortfeld hinkt etwas hinterher, Wörter werden darum
        nicht an Phrasen zerschnitten)."""
        roh = m.get("roh", m.get("text", ""))
        gesamt = _woerter(roh)
        self.ws_alle_n = len(gesamt)
        alle = gesamt[self.beitrag_start:]
        offen = "" if not alle or roh.endswith((" ", ".", ",", "!", "?", ";", ":")) else alle[-1]
        if offen != self.ws_offen:
            self.offen_seit = m.get("gehoert_bis_s", 0.0)
        self.ws_offen = offen
        fertig = alle[:-1] if offen else alle
        for z in self.zoegern:
            if z[2] is None and self.ws is not None and self._ws_bis() >= z[0] + self.ws.verzoegerung_ms / 1000:
                z[2] = len(alle)                                 # so viele Wörter standen vor dem Zögern
        for i in range(len(self.ws_woerter), len(fertig)):
            self.melden({"art": "wort", "wort": fertig[i], "nr": i, "gehoert_bis_s": round(m.get("gehoert_bis_s", 0), 2)})
        self.ws_woerter = fertig
        self._sinn_pruefen(fertig)
        self.ws_text = " ".join(alle)
        if self.ende_gemeldet and not self.spricht:
            # Nachzügler nach dem Ende: erst melden, wenn das Wortfeld den Beitrag ganz gehört hat und kein Wort mehr
            # offen ist (Probe 17.12.: nach Überlastung kam sonst Buchstabe für Buchstabe ein "ende_ergaenzt"), und
            # nie über einen schon genau nachgeprüften Wortlaut schreiben
            # (das Wortfeld kann schon schlafen gelegt sein und arbeitet in schluss() den Rest ab: Zeit aus der Meldung)
            verz = getattr(self.ws if self.ws is not None else self.ws_alt, "verzoegerung_ms", 0) / 1000
            durch = not offen and m.get("gehoert_bis_s", 0.0) + self.ws_start >= self.laut_ende_s + verz - 0.05
            if durch and not self.ende_geprueft and not self.ende_eigen and self.ws_text.strip() \
                    and _woerter(self.ws_text) != _woerter(self.letztes_ende):
                self.letztes_ende = self.ws_text
                self.melden(_reparatur({"art": "ende_ergaenzt", "text": self.letztes_ende}, self._mit_zoegern))
            return
        self.hypo = alle
        self.melden({"art": "teil", "text": self.ws_text, "fest": len(fertig),
                     "gehoert_bis_s": round(m.get("gehoert_bis_s", 0), 2)})

    # ---------- Zögern ("äh", "ähm") ----------
    def _zoegern_pruefen(self, r, laut):
        """Gefülltes Zögern: ein stimmhafter Laut, dessen Klang über 0,2 s gleich bleibt. In normaler Rede wechselt
        der Klang alle 50 bis 150 ms (Laut zu Laut); selbst langsame Rede hatte im Versuch keine so ruhige Strecke.
        Das Gehirn wertet "äh" als "ich rede noch" (Clark und Fox Tree 2002) und als Hinweis auf eine Korrektur."""
        stueck = np.concatenate([self.letzter_rahmen, r])
        self.letzter_rahmen = r
        if not laut:
            self._zoegern_ende()
            self.spektrum_alt = None
            self.rahmen_stimmhaft = False
            return
        leistung = np.abs(np.fft.rfft(stueck * _FENSTER)) ** 2
        band = leistung[2:80] + 1e-12                            # 100 Hz bis 4 kHz
        flach = float(np.exp(np.mean(np.log(band))) / np.mean(band))
        self.rahmen_stimmhaft = flach < STIMMHAFT_FLACH         # Obertöne statt Rauschen: Stimme, kein Husten
        if self.rahmen_stimmhaft:
            self.phrase_stimmhaft += 1
        sp = np.log(np.add.reduceat(leistung, _KANTEN)[:-1] / np.diff(_KANTEN) + 1e-9)   # Klanghülle in 12 Bändern
        if self.spektrum_alt is not None:
            fluss = float(np.mean(np.abs(sp - self.spektrum_alt)))
            if fluss < 0.28:
                if self.ruhig_s == 0.0:
                    self.ruhig_start = self.zeit_s - RAHMEN / self.rate
                self.ruhig_s += RAHMEN / self.rate
            else:
                self._zoegern_ende()
        self.spektrum_alt = sp

    def _zoegern_ende(self):
        if self.ruhig_s >= 0.2:
            self.zoegern.append([self.ruhig_start, self.ruhig_start + self.ruhig_s, None])
            self.wechsel.zoegern_ende = self.ruhig_start + self.ruhig_s
            self.melden({"art": "zoegern", "dauer_s": round(self.ruhig_s, 2), "zeit_s": round(self.ruhig_start, 2)})
        self.ruhig_s = 0.0

    def _mit_zoegern(self, text):
        """Vom Erkenner weggelassene "äh" an ihrer Stelle einsetzen (für die Versprecher-Erkennung)."""
        w = _woerter(text)
        if not self.zoegern or any(_rein(x) in ("äh", "ähm", "öhm", "hm") for x in w):
            return text
        for z in sorted((z for z in self.zoegern if z[2] is not None), key=lambda z: -z[2]):
            k = min(z[2], len(w))
            if 0 < k < len(w):
                vor = w[k - 1].rstrip(",")
                w = w[:k - 1] + [vor + ",", "äh,"] + w[k:]
        return " ".join(w)

    # ---------- Selbst sprechen (Überlappung) ----------
    def selbst_spricht(self, an, text=None):
        """Anima spricht (an) oder hat aufgehört. Wie beim Menschen bleibt das Ohr dabei offen: redet der andere
        dazwischen, hört man innerhalb von 1 bis 3 Silben auf (Schegloff 2000); kurzes "mhm" ist nur Rückmeldung
        (Ward und Tsukahara 2000). Die eigene Stimme rechnet der Browser heraus (Echo-Unterdrückung)."""
        if not an and self.selbst and not self.dazwischen_gemeldet and not self.spricht:
            gesagt = len(_woerter(self.ws_text)) if self.ws is not None else sum(len(_woerter(x)) for x in self.phrasen)
            if gesagt <= 2:                                      # nur "mhm", "ja genau": Rückmeldungen verwerfen
                self.phrasen, self.geprueft, self.letzte_phrase_ende = [], set(), None
            # mehr Worte: er hat wirklich etwas gesagt (leise oder ohne "dazwischen"), das geht nicht verloren
        if an and text:
            self.eigen_text = (self.eigen_text + " " + text).strip()[-2000:] if self.selbst else text
        if not an and self.selbst:
            self.eigen_bis = self.zeit_s + 2.0                   # Nachhall und Echo-Reste
            if self.eigen_text.rstrip().endswith("?"):
                self.frage_zeit = self.zeit_s
        if bool(an) != self.selbst:
            self.ueber_seit, self.ueber_laut, self.ueber_still = None, 0.0, 0.0
            self.dazwischen_gemeldet = False
        self.selbst = bool(an)

    def blick_setzen(self, auf_mich):
        """Kamera (später): sieht die Person Anima gerade an? None = unbekannt."""
        self.blick = None if auf_mich is None else (bool(auf_mich), self.zeit_s)

    def eigenton(self, ton, ab_s=0.0):
        """Efferenzkopie als Klang: der Ton, den Anima gerade abspielt (16 kHz). Das Ohr sagt daraus voraus, wie laut
        das eigene Echo im Mikrofon gleich ankommt, und zählt fürs Dazwischenreden nur, was darüber hinausgeht
        (wie die Hörrinde, die beim Sprechen die erwartete eigene Stimme dämpft). ab_s: Abspielbeginn ab jetzt."""
        ton = np.asarray(ton, np.float32)
        n = len(ton) // RAHMEN
        if n == 0:
            return
        fr = ton[: n * RAHMEN].reshape(n, RAHMEN)
        betont = np.diff(fr, axis=1, prepend=fr[:, :1])
        dbs = 10 * np.log10(np.mean(betont ** 2, axis=1) + 1e-10)
        schritt = RAHMEN / self.rate
        # Die gehörte Zeit springt in Mikrofon-Stücken (0,1 bis 0,5 s); die Seite meldet ab_s ab dem eigenen "jetzt".
        # Zwischen zwei Stücken mit der Wanduhr weiterzählen, sonst liegen die Pakete um bis zu ein Stück versetzt.
        jetzt = self.zeit_s
        wand = getattr(self, "_wand", None)
        if wand is not None:
            jetzt = wand[1] + min(1.0, max(0.0, time.monotonic() - wand[0]))
        ab = jetzt + float(ab_s)
        if self.ref_db is None or ab > self.ref_ab + len(self.ref_db) * schritt + 5.0:
            self.ref_db, self.ref_ab = dbs, ab
            # neue Äußerung: Messfenster leeren, die gelernte Verzögerung und Dämpfung bleiben (Raum, Lautsprecher)
            self.echo_mic, self.echo_ref = [], []
            self.echo_sicher = False                             # erst neu bestätigen, bis dahin vorsichtig
            return
        start = int(round((ab - self.ref_ab) / schritt))
        if start < 0:
            dbs = dbs[-start:]
            start = 0
        ende = start + len(dbs)
        if ende > len(self.ref_db):
            self.ref_db = np.concatenate([self.ref_db, np.full(ende - len(self.ref_db), -100.0)])
        self.ref_db[start:ende] = np.maximum(self.ref_db[start:ende], dbs)

    def _echo_erwartet(self, db):
        """Wie laut wäre Animas eigenes Echo in diesem Rahmen? Verzögerung (ECHO_VOR früher bis ECHO_MAX später als
        gemeldet: Abspielpuffer, Netz, auseinanderlaufende Uhren) und Dämpfung lernt es aus dem Vergleich Mikrofon
        gegen abgespielten Ton (Lautstärkeverlauf, Korrelation). Bis das eingemessen ist, zählt nichts, solange
        Anima spricht, als Unterbrechung."""
        if self.ref_db is None:
            return None
        schritt = RAHMEN / self.rate
        i = int(round((self.zeit_s - self.ref_ab) / schritt))
        if i + ECHO_VOR < 0 or i - ECHO_MAX >= len(self.ref_db):
            return None
        idx = i - np.arange(-ECHO_VOR, ECHO_MAX + 1)             # Spalte k = Verzögerung k - ECHO_VOR Rahmen
        ok = (idx >= 0) & (idx < len(self.ref_db))
        fenster = np.full(len(idx), -100.0)
        fenster[ok] = self.ref_db[idx[ok]]
        self.echo_mic.append(db)
        self.echo_ref.append(fenster)
        self.echo_mic, self.echo_ref = self.echo_mic[-ECHO_FENSTER:], self.echo_ref[-ECHO_FENSTER:]
        self.echo_zaehler = getattr(self, "echo_zaehler", 0) + 1
        if len(self.echo_mic) >= 30 and (self.echo_d is None or self.echo_zaehler % 10 == 0) and not self.dazwischen_gemeldet \
                and (self.ueber_seit is None or self.echo_d is None):
            self._echo_einmessen()
        if self.echo_d is None:
            return None if fenster.max() <= -60 else float("inf")
        if not self.echo_sicher:
            # Verzögerung in dieser Äußerung noch nicht bestätigt (Live 16.12.: gemerkte Verzögerung lag Sekunden
            # daneben, Echo-Rest nach der Echo-Unterdrückung des Browsers ist schwach): wie ein Mensch, der seinem
            # eigenen Hall nicht traut, zählt erst, was das lauteste mögliche eigene Echo deutlich übersteigt
            return float(fenster.max()) + self.echo_g
        lo, hi = max(0, self.echo_d - 5), min(len(fenster) - 1, self.echo_d + 5)   # ±50 ms Spiel
        return float(fenster[lo:hi + 1].max()) + self.echo_g

    def _echo_einmessen(self):
        m, rf = np.array(self.echo_mic), np.array(self.echo_ref)
        boden = self.boden if self.boden is not None else -100.0
        if (m > boden + 10).sum() < 10:
            return                                               # das Echo ist noch nicht angekommen
        mc = np.maximum(m, boden + 3)[:, None]
        rc = np.maximum(rf, -60.0)
        mc = mc - mc.mean()
        rc = rc - rc.mean(axis=0, keepdims=True)
        nenner = np.sqrt((mc ** 2).sum() * (rc ** 2).sum(axis=0)) + 1e-9
        korr = (mc * rc).sum(axis=0) / nenner
        d = int(np.argmax(korr))
        if korr[d] < 0.3:
            return
        alt = getattr(self, "echo_korr", None)
        if self.echo_d is not None and alt is not None and d != self.echo_d and korr[d] < korr[self.echo_d] + 0.1:
            d = self.echo_d                                      # bewährte Verzögerung behalten, nicht springen
        self.echo_korr = korr
        beide = (rf[:, d] > -60) & (m > boden + 6)
        if beide.sum() < 10:
            return
        self.echo_d, self.echo_g = d, float(np.median(m[beide] - rf[beide, d]))
        # bestätigt erst, wenn das Echo in dieser Äußerung klar zur Verzögerung passt (deutlich besser als der Rest)
        self.echo_sicher = bool(korr[d] >= 0.5 and korr[d] >= np.median(korr) + 0.25)

    def _ueberlappung(self, db):
        schritt = RAHMEN / self.rate
        erwartet = self._echo_erwartet(db)
        laut = db > self.boden + 15
        if erwartet is not None:
            laut = laut and db > erwartet + 10                   # nur, was Animas eigenes Echo deutlich übersteigt (Probe 4: Echo-Reste bis +12 dB bei schlechter Ausrichtung)
        if laut and not self.rahmen_stimmhaft:                   # laut, aber Rauschen: Husten, Räuspern, Zischlaut
            if self.ueber_seit is not None:
                self.ueber_rausch += schritt
            laut = False
        if laut:
            if self.ueber_seit is None:
                self.ueber_seit, self.ueber_laut, self.ueber_rausch = self.zeit_s, 0.0, 0.0
            self.ueber_laut += schritt
            self.ueber_still = 0.0
            grenze = max(0.35, 2 * self.wechsel.takt)            # etwa zwei Silben des Sprechers
            # Husten hat nur einzelne stimmhafte Rahmen (Protokoll: 9 bis 22 %), Rede ist überwiegend stimmhaft
            stimmhaft_anteil = self.ueber_laut / (self.ueber_laut + self.ueber_rausch)
            if not self.dazwischen_gemeldet and self.ueber_laut >= grenze and stimmhaft_anteil >= 0.5:
                self.dazwischen_gemeldet = True
                ref_bis = None if self.ref_db is None else round(self.ref_ab + len(self.ref_db) * schritt - self.zeit_s, 2)
                self.melden({"art": "dazwischen", "seit_s": round(self.zeit_s - self.ueber_seit, 2),
                             "stimmhaft": round(stimmhaft_anteil, 2), "echo_sicher": self.echo_sicher,
                             # zur Fehlersuche: Mikrofon, erwartetes Echo, wie weit der Bezugston noch reicht
                             "mic_db": round(float(db), 1),
                             "echo_db": None if erwartet is None else round(float(erwartet), 1),
                             "bezug_noch_s": ref_bis, "echo_verz": self.echo_d})
        elif self.ueber_seit is not None:
            self.ueber_still += schritt
            if self.ueber_still >= 0.2:
                if not self.dazwischen_gemeldet and self.ueber_laut >= 0.08:
                    self.melden({"art": "rueckmeldung", "dauer_s": round(self.ueber_laut, 2)})
                self.ueber_seit, self.ueber_laut = None, 0.0

    def _ws_bis(self):
        """Bis wohin (gehörte Zeit seit Beginn) das fortlaufende Wortfeld schon gehört hat."""
        return self.ws.gehoert_bis + self.ws_start

    def phrasen_woerter(self):
        return [w for p in self.phrasen for w in _woerter(p)]

    def _sinn_pruefen(self, fertig):
        """Planungsbeginn: sobald ein Stück Wortlaut abgeschlossen wirkt, darf der Planer schon anfangen
        (Bögels 2015: etwa 0,5 s nach der entscheidenden Information). Neu gemeldet alle drei weiteren Wörter."""
        if len(fertig) >= max(3, self.sinn_n + 3) and _rein(fertig[-1]) not in OFFENE_ENDEN:
            self.sinn_n = len(fertig)
            self.melden({"art": "sinn_klar", "text": " ".join(fertig), "woerter": len(fertig),
                         "zeit_s": round(self.zeit_s, 2)})

    def _wortlage(self):
        """Für das Startsignal: bisher erkannte Wörter und ob das Wortfeld das Verstummen schon gehört hat."""
        if self.ws is not None:
            durch = self._ws_bis() >= self.laut_ende_s + self.ws.verzoegerung_ms / 1000 - 0.05
            stabil = not self.ws_offen or self.ws.gehoert_bis - self.offen_seit >= 0.2
            return _woerter(self.ws_text), durch and stabil
        return self.phrasen_woerter() + list(self.hypo), self.hypo_bis >= self.laut_bis > 0

    def _kern_pruefen(self):
        """Silbenkern = Gipfel der Lautstärke (12 ms geglättet minus 120 ms), gerade überschritten.
        Die Kerne geben den Takt des Sprechers (für das Startsignal); ohne fortlaufendes Wortfeld stoßen sie
        außerdem die Erkennung an."""
        p = np.asarray(self.pegel[-16:], np.float32)
        if len(p) < 5:
            return
        kurz = np.convolve(p, np.ones(2) / 2, "valid")
        lang = float(np.mean(self.pegel[-12:]))
        if kurz[-2] >= kurz[-3] and kurz[-2] > kurz[-1] and kurz[-2] > lang + 0.5:
            jetzt = self.zeit_s
            if jetzt - self.letzter_kern >= 0.09:
                self.letzter_kern = jetzt
                self.wechsel.kern(jetzt - 0.01)
                if self.ws is None and self.strom_fabrik is None and jetzt - self.letzter_anstoss >= self.min_abstand_s:
                    self._anstossen()
        elif self.ws is None and self.strom_fabrik is None and self.zeit_s - self.letzter_anstoss >= self.max_ohne_anstoss_s and len(self.phrase) > self.rate * 0.3:
            self._anstossen()                                    # langer Laut ohne neuen Kern (gedehnte Silbe)

    # ---------- Wortfeld ----------
    def _anstossen(self):
        if self.besetzt:
            return                                               # Takt verpasst: vorige Erkennung läuft noch
        self.letzter_anstoss = self.zeit_s
        self.besetzt = True
        self.anstoesse += 1
        ton = self.phrase.copy()
        self.t_sent = self.uhr()
        if self.hintergrund:
            threading.Thread(target=self._erkennen, args=(ton, self.zeit_s, len(ton)), daemon=True).start()
        else:
            self._erkennen(ton, self.zeit_s, len(ton))

    def _erkennen(self, ton, gehoert_bis, laenge=None):
        try:
            text = self.schnell(ton, self.rate) or ""
        except Exception as ex:
            text = None
            self.melden({"art": "fehler", "fehler": repr(ex)})
        self.besetzt = False
        if text is None:
            return
        self.hypo_alt, self.hypo = self.hypo, _woerter(text)
        self.hypo_bis, self.hypo_text = (laenge if laenge is not None else len(ton)), text
        # Kohorte: fest ist, was in zwei Anstößen hintereinander gleich blieb
        stabil = 0
        for a, b in zip(self.hypo_alt, self.hypo):
            if _rein(a) != _rein(b):
                break
            stabil += 1
        stabil = max(stabil, self.erkannt) if len(self.hypo) >= self.erkannt else stabil
        for i in range(self.erkannt, min(stabil, len(self.hypo))):
            self.melden({"art": "wort", "wort": self.hypo[i], "nr": i, "gehoert_bis_s": round(gehoert_bis, 2),
                         "rechen_s": round(self.uhr() - self.t_sent, 3)})
        self.erkannt = max(self.erkannt, min(stabil, len(self.hypo)))
        self._sinn_pruefen(self.phrasen_woerter() + self.hypo[:self.erkannt])
        self.melden({"art": "teil", "text": " ".join(self.phrasen + [" ".join(self.hypo)]).strip(),
                     "fest": self.erkannt, "gehoert_bis_s": round(gehoert_bis, 2)})

    # ---------- Phrase und Ende ----------
    def _phrase_abschliessen(self):
        ton, self.spricht = self.phrase, False
        while self.besetzt:                                      # letzte schnelle Erkennung abwarten
            time.sleep(0.005)
        t0 = self.uhr()
        if self.ws is not None:
            w = _woerter(self.ws_text)
            text = " ".join(w[self.ws_phrasen_bis:])             # nur zur Anzeige; der Redebeitrag zählt als Ganzes
            self.ws_phrasen_bis = len(w)
        elif self.hypo_bis >= self.laut_bis and self.hypo_text:
            text = self.hypo_text                                # alles Gesprochene ist schon erkannt
        else:
            try:
                text = self.schnell(ton, self.rate) or ""
            except Exception:
                text = " ".join(self.hypo)
        rechen = self.uhr() - t0
        laut_n = max(1, len(self.pegel))
        # 0,2 bis 1 s: kürzere stimmlose Stöße (Atem, Klicken, Wortsplitter) bleiben wie bisher, gemessen 15.12.:
        # an 41 echten Phrasen waren nur zwei Stöße von 0,13 s stimmlos, kein längerer
        if self.rate * 0.2 <= len(ton) < self.rate * 1.0 and self.phrase_stimmhaft / laut_n < 0.25:
            # Husten, Räuspern, Niesen: kurzer Stoß ohne Obertöne. Das Gehirn ordnet so etwas nicht der Sprache zu
            # (keine Wörter, kein Redeende, kein Stimmabdruck), nimmt es aber wahr
            self.melden({"art": "husten", "dauer_s": round(len(ton) / self.rate, 2),
                         "stimmhaft": round(self.phrase_stimmhaft / laut_n, 2)})
            self.phrase = np.zeros(0, np.float32)
            self.pegel, self.hypo_alt, self.hypo, self.erkannt = [], [], [], 0
            self.laut_bis, self.hypo_bis, self.hypo_text = 0, -1, ""
            self.phrase_stimmhaft = 0
            self.weiter_offen = None
            if not self.phrasen:
                self.beitrag_beginn = None
            self._ende_pruefen()
            return
        self.phrase_stimmhaft = 0
        for i in range(self.erkannt, len(_woerter(text))):
            self.melden({"art": "wort", "wort": _woerter(text)[i], "nr": i, "gehoert_bis_s": round(self.zeit_s, 2),
                         "rechen_s": round(rechen, 3)})
        ton_ende = self._grenzton(ton)
        nr = len(self.phrasen)
        self.phrasen.append(text)
        self.letzte_phrase_ende = (text, ton_ende)
        self.melden({"art": "phrase", "nr": nr, "text": text, "grenzton": ton_ende,
                     "fertig_nach_pause_s": round(self.stille_s + rechen, 3)})
        if self.genau is not None:
            if self.hintergrund:
                threading.Thread(target=self._nachpruefen, args=(nr, ton, text, self.phrasen, self.geprueft), daemon=True).start()
            else:
                self._nachpruefen(nr, ton, text, self.phrasen, self.geprueft)
        if self.gefuehl is not None:
            self.beitrag_ton.append(ton)
        if self.pegel and self.boden is not None:
            self.beitrag_pegel.setdefault(self.beitrag_zahl, []).append(float(np.median(self.pegel)) - self.boden)
        if self.stimmen is not None and len(ton) >= int(0.6 * self.rate):
            if self.hintergrund:
                b = self.beitrag_zahl
                self.sprecher_offen[b] = self.sprecher_offen.get(b, 0) + 1
                threading.Thread(target=self._wer_spricht, args=(nr, ton, b), daemon=True).start()
            else:
                b = self.beitrag_zahl
                self.sprecher_offen[b] = self.sprecher_offen.get(b, 0) + 1
                self._wer_spricht(nr, ton, b)
        self.phrase = np.zeros(0, np.float32)
        self.pegel, self.hypo_alt, self.hypo, self.erkannt = [], [], [], 0
        self.laut_bis, self.hypo_bis, self.hypo_text = 0, -1, ""
        self._ende_pruefen()

    def _gefuehl_hoeren(self, ton, b=None):
        """Tonfall des ganzen Redebeitrags bewerten (rechte Hörrinde, Mandelkern): kommt kurz nach "ende"."""
        try:
            g = self.gefuehl(ton, self.rate)
        except Exception as ex:
            self.melden({"art": "fehler", "fehler": "Gefühl: " + repr(ex)})
            return
        if g:
            wer = self.sprecher_je_beitrag.get(b)
            self.melden(dict({"art": "gefuehl", "sprecher": wer[0] if wer else None,
                              "sprecher_sicher": bool(wer and wer[2])}, **g))

    def _efferenz_erklaert(self, b, v, wahrsch, stimmen):
        """Spricht Anima gerade selbst (oder hallt es nach) und hat niemand dazwischengeredet, ist die Stimme Animas
        eigene: die Efferenzkopie sagt es, nicht der Klang (wie das Gehirn die eigene Stimme beim Sprechen
        markiert, auch wenn sie im Raum anders klingt). Kurze Füllwörter ("Hmmm", "äh") geben unsichere
        Abdrücke und wurden sonst zu immer neuen "Unbekannten". Nur eine sicher erkannte andere bekannte Person
        gilt dann trotzdem nicht als Anima selbst. -> (SELBST, Ähnlichkeit) oder None."""
        from .adressat import SELBST
        beginn = self.beitrag_beginn if self.beitrag_beginn is not None else self.zeit_s
        if v is None or self.dazwischen_gemeldet or not (self.selbst or beginn <= self.eigen_bis):
            return None
        # Keine Ausnahme für "klingt wie Lukas": Animas Echo im Raum kann seinem Abdruck ähneln (Probe 3, 02:55).
        # Redet wirklich jemand dazwischen, hebt sich das über das erwartete Echo, und dann gilt
        # dazwischen_gemeldet (oben): erst dann entscheidet der Klang.
        wert = round(float(stimmen.bekannt[SELBST][0] @ v), 3) if SELBST in stimmen.bekannt else 0.0
        self.eigen_beitraege.add(b)
        return SELBST, wert

    def _wer_spricht(self, nr, ton, b=0):
        """Stimmfelder: wer hat diese Phrase gesprochen? Bekannte Person stellt das Einstellen auf sie ein.
        Nur eine sichere Zuordnung gilt; zwischen den Schwellen ist es eine Vermutung ("sicher": False).
        Kam das "ende" des Redebeitrags schon, trägt die Meldung "nachtrag": True (das "ende" hatte "sprecher_folgt")."""
        abdruck, stimmen = self.stimmen
        wahrsch, eigen = {}, None
        try:
            v = abdruck(ton, self.rate)
            wahrsch = stimmen.wahrscheinlichkeiten(v, self._vorwissen()) if v is not None else {}
            eigen = self._efferenz_erklaert(b, v, wahrsch, stimmen)
            name, wert = eigen if eigen else stimmen.erkennen(v)
        except Exception as ex:
            self.melden({"art": "fehler", "fehler": "Stimmabdruck: " + repr(ex)})
            name, wert = None, 0.0
        finally:
            self.sprecher_offen[b] = max(0, self.sprecher_offen.get(b, 1) - 1)
        if name is None:
            return
        from .stimmen import WAHRSCHEINLICH_SICHER
        bekannte = [(n, q) for n, q in wahrsch.items() if not n.startswith("unbekannt")]
        nachgelernt = False
        if not eigen and bekannte and bekannte[0][0] != name and bekannte[0][1] >= WAHRSCHEINLICH_SICHER:
            name = bekannte[0][0]                                # Vorwissen hat den knappen Fall entschieden
            wert = round(float(stimmen.bekannt[name][0] @ v), 3)
            beginn = self.beitrag_beginn if self.beitrag_beginn is not None else self.zeit_s
            ihre_zeit = self.selbst or beginn <= self.eigen_bis
            if bekannte[0][1] >= 0.85 and wert >= 0.45 and not ihre_zeit:   # nie aus Gehörtem lernen, in dem Anima mitklingt
                nachgelernt = stimmen.anlernen(name, v)          # Stimme klingt heute anders: dazulernen
        p_name = wahrsch.get(name, 1.0)
        sicher = bool(eigen) or name.startswith("unbekannt_") and stimmen.sicher(name, wert) or \
            (not name.startswith("unbekannt_") and (p_name >= 0.85 or (stimmen.sicher(name, wert) and p_name >= WAHRSCHEINLICH_SICHER)))
        # Zwei Möglichkeiten liegen nah beieinander (zwei Bekannte, oder bekannt gegen fremd):
        # wie ein Mensch kurz nachfragen ("Lukas, bist du das?"); die Antwort lernt die Stimme dazu (/das_war)
        zweite = next((q for n, q in wahrsch.items() if n != (bekannte[0][0] if bekannte else None)), 0.0)
        nachfragen = not eigen and bool(bekannte) and 0.3 <= bekannte[0][1] < 0.85 and zweite >= 0.15 and not sicher
        pegel = self.beitrag_pegel.get(b, [])
        if sicher and pegel:
            self.pegel_je.setdefault(name, []).append(pegel[-1])
            self.pegel_je[name] = self.pegel_je[name][-30:]
        alt = self.sprecher_je_beitrag.get(b)
        if alt is None or (sicher, wert) > (alt[2], alt[1]):
            self.sprecher_je_beitrag[b] = (name, wert, sicher)
        self.melden({"art": "sprecher", "nr": nr, "name": name, "aehnlichkeit": wert, "sicher": sicher,
                     "bekannt": not name.startswith("unbekannt_"), "nachtrag": b < self.beitrag_zahl,
                     "wahrscheinlich": dict(list(wahrsch.items())[:3]), "nachfragen": nachfragen,
                     "nachgelernt": bool(nachgelernt), **({"grund": "efferenzkopie"} if eigen else {})})
        if not sicher:
            return
        from .adressat import SELBST
        # Eine unbekannte Stimme zählt erst als weitere Person, wenn sie mindestens zweimal und in längeren
        # Stücken (ab 1,5 s) auftaucht: kurze Stücke wie "Hallo" geben unsichere Abdrücke, und eine heisere Stimme
        # zerfiel im Livetest 16.12. in mehrere "Unbekannte" (dann hieß es "3 Stimmen im Raum" und Anima schwieg)
        zaehlt = not name.startswith("unbekannt_") or (
            len(ton) >= int(1.5 * self.rate) and stimmen.anzahl(name) >= 2)
        if name != SELBST and b not in self.eigen_beitraege and zaehlt:
            if name not in self.stimmen_zeit:
                self.neu_im_beitrag.setdefault(b, set()).add(name)  # zählt erst sicher, wenn es nicht Animas Echo war
            self.stimmen_zeit[name] = self.zeit_s
        self.sprecher = name
        if not self.anpassung_fest and self.anpassung_ordner and not name.startswith("unbekannt_"):
            from .anpassung import SprecherAnpassung
            if name not in self._anpassungen:
                self._anpassungen[name] = SprecherAnpassung(name, self.anpassung_ordner)
            self.anpassung = self._anpassungen[name]

    def _anpassung_passt(self):
        """Gehört die Anpassung zur Person, die gerade spricht? Wurde die Sitzung mit fester Person gestartet
        (sprecher=lukas), aber der Stimmabdruck erkennt jemand anderen (etwa eine Probe-Stimme), wird für diese
        Person weder gelernt noch angewandt (Lukas 16.12.: eine fremde Stimme darf nie als seine zählen)."""
        if self.anpassung is None:
            return False
        if not self.anpassung_fest or not self.sprecher:
            return True
        return self.sprecher == getattr(self.anpassung, "name", self.sprecher)

    def berichtigt(self, gehoert, richtig, name=None):
        """Die Person hat einen falsch verstandenen Text selbst verbessert ("falsch verstanden" auf der Chatseite).
        Die Wörter, die anders sind, lernt die Anpassung dieser Person sofort. -> (name, gelernte Unterschiede)."""
        from .anpassung import AB_WIE_OFT, SprecherAnpassung
        name = name or self.sprecher or self.partner
        if self.anpassung_fest and (not name or name == getattr(self.anpassung, "name", None)):
            anp = self.anpassung
        elif name and self.anpassung_ordner and not name.startswith("unbekannt_"):
            anp = self._anpassungen.setdefault(name, SprecherAnpassung(name, self.anpassung_ordner))
        else:
            return name, []
        u = unterschiede(gehoert, richtig)
        if u:
            anp.lernen(u, gewicht=AB_WIE_OFT)
        return getattr(anp, "name", name), u

    def _vorwissen(self):
        """Erwartung vor dem Hören: wer gerade sprach und wer im Raum ist, ist wahrscheinlicher (Kontext wie im Gehirn)."""
        v = {}
        for n, t in self.stimmen_zeit.items():
            if self.zeit_s - t <= 60.0:
                v[n] = 1.5
        if self.partner:
            v[self.partner] = v.get(self.partner, 1.0) * 1.5
        if self.sprecher:
            v[self.sprecher] = v.get(self.sprecher, 1.0) * 1.3
        da = [n for n, t in self.stimmen_zeit.items() if self.zeit_s - t <= 60.0]
        if self.partner and da == [self.partner]:
            # allein mit ihm und das Gespräch läuft: klingt er heiser oder weit weg, bleibt er trotzdem er
            v[self.partner] = v.get(self.partner, 1.0) * 4.0
        return v

    def _gewoehnung_datei(self):
        import os
        return os.path.join(self.anpassung_ordner, "_ansprechen.json") if self.anpassung_ordner else None

    def _gewoehnung_laden(self):
        import json
        p = self._gewoehnung_datei()
        try:
            with open(p, encoding="utf-8") as f:
                return {k: float(x) for k, x in json.load(f).items()}
        except (TypeError, OSError, ValueError, AttributeError):
            return {}

    def _gewoehnung_lernen(self, name, schritt):
        import json, os
        if not name:
            return
        self.gewoehnung[name] = round(max(-0.3, min(0.3, self.gewoehnung.get(name, 0.0) + schritt)), 3)
        p = self._gewoehnung_datei()
        if p:
            try:
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w", encoding="utf-8") as f:
                    json.dump(self.gewoehnung, f)
            except OSError:
                pass

    def _hinweis_folgen(self, a, wer, text):
        """Jemand sagt ausdrücklich, wer gemeint ist: übergangenen Redebeitrag nachholen und daraus lernen."""
        from .adressat import hinweis
        art, wort = hinweis(text)
        jetzt = self.zeit_s
        offen = [e for e in reversed(self.letzte_enden[:-1]) if jetzt - e[0] <= 60.0 and e[3] != "an_mich"]
        ziel = None
        if art == "ich":
            self._gewoehnung_lernen(wer, 0.15)
            ziel = next((e for e in offen if e[1] == wer), None) if wer else (offen[0] if offen else None)
        elif art == "andere":
            ziel = next((e for e in offen if e[1] and wort and e[1].startswith(wort)), None) or \
                next((e for e in offen if wer is None or e[1] != wer), None)
            if ziel and ziel[1]:
                self._gewoehnung_lernen(ziel[1], 0.15)
                self.partner = ziel[1]
        elif art == "nicht":
            self._gewoehnung_lernen(wer, -0.1)
        if ziel:
            self.melden({"art": "nachholen", "text": ziel[2], "sprecher": ziel[1], "vor_s": round(jetzt - ziel[0], 1),
                         "grund": "ich" if art == "ich" else "andere"})

    def _nachpruefen(self, nr, ton, schnell_text, liste, geprueft):
        """Langsamere, genauere Erkennung der fertigen Phrase (wie die spätere Neudeutung im Gehirn).
        Sind alle Phrasen eines schon abgegebenen Redebeitrags geprüft, ersetzt der geprüfte Text den schnellen."""
        t0 = self.uhr()
        try:
            text = (self.genau(ton, self.rate) or "").strip()
        except Exception:
            return
        if not text or nr >= len(liste):
            return
        if text != schnell_text:
            self.melden({"art": "nachgeprueft", "nr": nr, "vorher": schnell_text, "text": text,
                         "rechen_s": round(self.uhr() - t0, 3)})
        liste[nr] = text
        geprueft.add(nr)
        if self.lernstoff is not None and not self.selbst and self.zeit_s - len(ton) / self.rate > self.eigen_bis:
            # Lernstoff für die nachgebaute Hörrinde: Satz einer anderen Person mit genau geprüftem Wortlaut
            try:
                self.lernstoff(ton, text)
            except Exception:
                pass
        if liste is not self.phrasen and len(geprueft) == len(liste):
            neu = " ".join(liste).strip()
            roh = getattr(self, "letztes_ende_roh", self.letztes_ende)
            if self._anpassung_passt() and neu:
                self.anpassung.lernen(unterschiede(roh, neu))
            if neu and neu != self.letztes_ende and _woerter(neu) != _woerter(self.letztes_ende) and not self.ende_eigen:
                m = {"art": "ende_ergaenzt", "text": neu, "nachgeprueft": True}
                u = unterschiede(self.letztes_ende, neu)
                if u:
                    m["unsicher"] = u                            # hier waren schneller und genauer Weg uneins
                self.letztes_ende = neu
                self.ende_geprueft = True
                self.melden(_reparatur(m, self._mit_zoegern))

    def _grenzton(self, ton):
        """Rechte Hälfte: Tonhöhe der letzten 0,6 s, Ende fallend, steigend oder schwebend."""
        stueck = ton[-int(0.6 * self.rate):]
        if len(stueck) < int(0.2 * self.rate):
            return "unklar"
        _, f0, klar = self.coll.periodizitaet(self.schnecke(stueck))
        f0 = np.asarray(f0, float)
        gut = (f0 > 60) & (np.asarray(klar) > 0.3)
        if gut.sum() < 6:
            return "unklar"
        st = halbtoene(f0[gut])
        drittel = max(2, len(st) // 3)
        d = float(np.median(st[-drittel:]) - np.median(st[:drittel]))
        return "steigend" if d > 1.5 else "fallend" if d < -1.0 else "schwebend"

    def _ende_pruefen(self):
        """Ende des Redebeitrags: Wortlaut zu Ende (links) und Grenzton (rechts) zusammen."""
        if not self.letzte_phrase_ende or self.ende_gemeldet:
            return
        if self.selbst and not self.dazwischen_gemeldet:
            return                                               # nur "mhm" während Anima spricht: kein neuer Redebeitrag
        hinterher = self.ws is not None and \
            self._ws_bis() < self.laut_ende_s + self.ws.verzoegerung_ms / 1000 + 0.2
        if hinterher and self.stille_s < 1.5:
            return                                               # das Wortfeld hat das Ende noch nicht ganz gehört
        if hinterher and self.stille_s < 6.0:
            # Rechner überlastet (z. B. Modell lädt, Speicher lagert aus): lieber warten als leer abgeben
            if not self.ueberlast_gemeldet:
                self.ueberlast_gemeldet = True
                self.melden({"art": "ueberlastet", "rueckstand_s": round(self.laut_ende_s - self._ws_bis(), 2)})
            return
        if self.ws is not None and self.ws_offen and self.ws.gehoert_bis - self.offen_seit < 0.3 and self.stille_s < 1.2:
            return                                               # das letzte Wort kann noch wachsen
        if self.ws is not None:
            self.letzte_phrase_ende = (self.ws_text, self.letzte_phrase_ende[1])
        text, ton = self.letzte_phrase_ende
        w = [_rein(x) for x in _woerter(text)]
        satz_zu = bool(w) and w[-1] not in OFFENE_ENDEN and not text.rstrip().endswith((",", "-"))
        ton_zu = ton in ("fallend", "steigend")
        sicher = satz_zu and ton_zu
        warten = self.ende_sicher_s if sicher else (self.ende_unsicher_s * (0.7 if satz_zu or ton_zu else 1.0))
        if self.stille_s >= warten:
            self.ende_gemeldet = True
            self.ende_zeit = self.zeit_s
            self.letztes_ende = self.ws_text if self.ws is not None else " ".join(self.phrasen).strip()
            self.letztes_ende_roh = self.letztes_ende
            self.ende_geprueft = False
            geprueft_text = " ".join(self.phrasen).strip()
            if self.phrasen and len(self.geprueft) >= len(self.phrasen) and geprueft_text:
                # Die genaue Nachprüfung war schon vor dem Ende fertig (Probe 17.12.: das fortlaufende Wortfeld hing
                # nach dem Start, "ende" ging leer raus, obwohl der richtige Wortlaut längst da war). Dann gilt sie,
                # und es lernt hier statt später in _nachpruefen
                if self._anpassung_passt() and self.letztes_ende_roh.strip():
                    self.anpassung.lernen(unterschiede(self.letztes_ende_roh, geprueft_text))
                self.letztes_ende = geprueft_text
                self.ende_geprueft = True
            elif self.ws is not None and not self.letztes_ende.strip() and geprueft_text:
                self.letztes_ende = geprueft_text                # fortlaufendes Wortfeld leer: schneller Phrasentext
            angepasst = []
            if self._anpassung_passt():
                self.letztes_ende, angepasst = self.anpassung.anwenden(self.letztes_ende)
            m = {"art": "ende", "text": self.letztes_ende, "sicher": sicher,
                 "satz_zu": satz_zu, "grenzton": ton, "nach_pause_s": round(self.stille_s, 2)}
            if angepasst:
                m["angepasst"] = angepasst                       # gelernte Fehlhörungen dieser Person berichtigt
            b = self.beitrag_zahl
            wer = self.sprecher_je_beitrag.get(b)
            if wer:
                m["sprecher"], m["sprecher_sicher"] = wer[0], wer[2]
            elif self.sprecher_offen.get(b):
                m["sprecher_folgt"] = True                       # Stimmabdruck rechnet noch: "sprecher" mit nachtrag folgt
            from . import adressat
            anteil = adressat.eigenanteil(self.letztes_ende, self.eigen_text) if (
                self.selbst or (self.beitrag_beginn if self.beitrag_beginn is not None else self.zeit_s) <= self.eigen_bis) else 0.0
            in_ihrer_zeit = self.selbst or (self.beitrag_beginn if self.beitrag_beginn is not None else self.zeit_s) <= self.eigen_bis
            n_w = len(adressat.woerter(self.letztes_ende))
            if (wer and wer[0] == adressat.SELBST and wer[2]) or (anteil >= 0.6 and n_w >= 2) or \
                    (anteil == 1.0 and n_w == 1) or (in_ihrer_zeit and n_w == 0):
                # Efferenzkopie passt: das war Anima selbst (Echo-Rest), nicht er
                self.melden({"art": "eigen", "text": self.letztes_ende, "anteil": round(anteil, 2)})
                self.ende_eigen = True
                self.eigen_beitraege = (self.eigen_beitraege | {b}) if len(self.eigen_beitraege) < 50 else {b}
                for n in self.neu_im_beitrag.pop(b, set()):
                    self.stimmen_zeit.pop(n, None)               # Animas Echo ist keine weitere Person im Raum
                self.phrasen, self.geprueft, self.beitrag_ton = [], set(), []
                self.beitrag_zahl += 1
                self.beitrag_beginn = None
                return
            m["quelle"] = "aussen"
            self.ende_eigen = False
            jetzt = self.zeit_s
            personen = sum(1 for t in self.stimmen_zeit.values() if jetzt - t <= 60.0) or 1
            blick = self.blick[0] if self.blick and jetzt - self.blick[1] <= 3.0 else None
            beginn = self.beitrag_beginn if self.beitrag_beginn is not None else jetzt
            frage = beginn - self.frage_zeit if self.frage_zeit is not None and self.frage_zeit <= beginn + 0.5 else None
            name = wer[0] if wer and wer[2] else None
            naeher = None
            if name and len(self.pegel_je.get(name, [])) >= 3 and self.beitrag_pegel.get(b):
                naeher = float(np.median(self.beitrag_pegel[b])) - float(np.median(self.pegel_je[name]))
            a = adressat.bewerten(self.letztes_ende, name, personen, self.partner, frage, blick,
                                  namen=list(self.stimmen_zeit), gewoehnung=self.gewoehnung.get(name, 0.0) if name else 0.0,
                                  naeher_db=naeher)
            m["angesprochen"] = a
            if a["stufe"] == "an_mich" and name:
                self.partner = name
            folgen = (a, name, self.letztes_ende) if a.get("hinweis") else None
            self.letzte_enden = (self.letzte_enden + [(self.zeit_s, name, self.letztes_ende, a["stufe"])])[-10:]
            self.frage_zeit = None
            if hinterher or (self.ws is not None and not self.letztes_ende.strip()):
                m["ueberlastet"] = True                          # Text fehlt oder ist unvollständig: nachfragen
            self.ueberlast_gemeldet = False
            self.melden(_reparatur(m, self._mit_zoegern))
            if folgen:
                self._hinweis_folgen(*folgen)
            if self.gefuehl is not None and self.beitrag_ton:
                ton_b, self.beitrag_ton = np.concatenate(self.beitrag_ton)[-self.rate * 20:], []
                if self.hintergrund:
                    threading.Thread(target=self._gefuehl_hoeren, args=(ton_b, b), daemon=True).start()
                else:
                    self._gefuehl_hoeren(ton_b, b)
            self.phrasen, self.geprueft = [], set()
            self.beitrag_zahl += 1
            self.beitrag_beginn = None
            for alt in [k for k in self.sprecher_je_beitrag if k < self.beitrag_zahl - 20]:
                self.sprecher_je_beitrag.pop(alt, None)
            for alt in [k for k in self.beitrag_pegel if k < self.beitrag_zahl - 20]:
                self.beitrag_pegel.pop(alt, None)
        elif sicher and self.stille_s < 0.02:
            self.melden({"art": "ende_erwartet", "text": " ".join(self.phrasen).strip()})

    def schluss(self):
        """Aufnahme vorbei: offene Phrase abschließen und Ende melden."""
        if len(self.phrase):
            self.stille_s = max(self.stille_s, self.pause_phrase_s)
            self._phrase_abschliessen()
        if self.phrasen and not self.ende_gemeldet:
            self.stille_s = max(self.stille_s, 2.0)
            self._ende_pruefen()
        if self.ws is not None:
            ws, self.ws = self.ws, None
            threading.Thread(target=ws.schluss, daemon=True).start()
