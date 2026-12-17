"""Die nachgebaute Hörrinde als fortlaufender Strom: Schwingung rein, Wörter raus (Stufen 1 bis 5 zusammen).

Ablauf je 10 ms wie im Gehirn: Schnecke -> Lautmerkmale und Laute (obere Schläfenwindung) -> Lautfolge des laufenden
Worts -> Wettbewerb der Wörter mit Vorhersage -> beim Wortgrenzen-Ereignis (Zurücksetzen) steht das Wort fest.
Ist ein Wort schon vor seinem Ende sicher (wie beim Menschen oft nach der Hälfte), kommt "wort_vorab".
Meldungen: laut {laut, t}, wort_vorab {wort, sicherheit, t}, wort {wort, sicherheit, laute, t, kandidaten}.
"""
import numpy as np

from ..ohr import Schnecke
from .kohorte import Kohorte
from .laute import ZEICHEN, GRENZE, NR
from .merkmale import Hoerrinde, huellen_log, zusammensetzen, TAKT

NEU_AB = 0.35                       # passt selbst das beste bekannte Wort schlechter (je Laut), ist es ein neues Wort
VORLAUF_S = 0.1                     # Schneckenfilter brauchen etwas Vergangenheit (Einschwingen)


class Nachbau:
    def __init__(self, modell, wortschatz, melden, rate=16000, vorab_ab=0.8, faeden=2):
        self.rinde = Hoerrinde(modell, faeden=faeden)
        self.kohorte = Kohorte(wortschatz)
        self.melden, self.rate, self.vorab_ab = melden, rate, vorab_ab
        self.schnecke = Schnecke(rate=rate)
        self.rest = np.zeros(0, np.float32)
        self.vor = np.zeros(0, np.float32)
        self.bezug, self.letzte_spalte = None, None
        self.t = 0.0
        self.alt = 0                                            # zuletzt gewinnendes Zeichen (gleiche zusammenfassen)
        self.wort_laute, self.vorab_gemeldet = [], False
        self.vorher, self.erwartet = "<s>", None
        self.woerter = []

    def erwarten(self, woerter):
        """Vorhersage von oben: {wort: Wahrscheinlichkeit} aus dem Sprachmodell (Sprachzentren)."""
        self.erwartet = {w.lower(): float(p) for w, p in (woerter or {}).items()} or None

    def hinein(self, ton):
        x = np.concatenate([self.rest, np.asarray(ton, np.float32).ravel()])
        schritt = self.rate // TAKT
        n = len(x) // schritt
        if n == 0:
            self.rest = x
            return
        neu, self.rest = x[:n * schritt], x[n * schritt:]
        vorlauf = self.vor[-int(VORLAUF_S * self.rate) // schritt * schritt:]
        log = huellen_log(np.concatenate([vorlauf, neu]), self.rate, self.schnecke)[:, -n:]
        self.vor = np.concatenate([self.vor, neu])[-int(VORLAUF_S * self.rate):]
        m = float(np.median(log))
        # Gewöhnung an die Lautstärke über einige Sekunden (wie die Regelung im Innenohr)
        self.bezug = m if self.bezug is None else self.bezug + (m - self.bezug) * min(1.0, n / 300)
        eing = zusammensetzen(log, self.bezug, self.letzte_spalte)
        self.letzte_spalte = log[:, -1] - self.bezug
        p, _ = self.rinde.hoeren(eing)
        for k in p.argmax(-1):
            self.t += 1 / TAKT
            self._zeichen(int(k), p)

    def _zeichen(self, k, p):
        if k == self.alt or k == 0:
            self.alt = k
            return
        self.alt = k
        z = ZEICHEN[k]
        if z == GRENZE:
            self._wort_fertig()
            return
        self.wort_laute.append(z)
        self.melden({"art": "laut", "laut": z, "t": round(self.t, 2)})
        k5 = self.kohorte.bewerten(self.wort_laute, False, self.vorher, self.erwartet, oben=1)
        if k5 and not self.vorab_gemeldet and k5[0][1] >= self.vorab_ab and len(self.wort_laute) >= 2:
            self.vorab_gemeldet = True
            self.melden({"art": "wort_vorab", "wort": k5[0][0], "sicherheit": round(k5[0][1], 2),
                         "nach_lauten": len(self.wort_laute), "t": round(self.t, 2)})

    def _wort_fertig(self):
        if not self.wort_laute:
            return
        k, abw = self.kohorte.bewerten(self.wort_laute, True, self.vorher, self.erwartet, oben=3, abweichung=True)
        if len(self.wort_laute) >= 2 and abw > NEU_AB:
            # Kein bekanntes Wort passt, aber die Hörrinde hat eine Wortgrenze gehört (aus Betonung, Silben und
            # Lautfolgen, ohne Wörterbuch): ein neues Wort. Als Lautfolge festhalten und sofort lernen; beim nächsten
            # Mal wird es erkannt. Die Schreibweise kann später aus dem Gespräch kommen.
            name = self.kohorte.ws.neues_wort(self.wort_laute)
            self.melden({"art": "wort", "wort": name, "neu": True, "sicherheit": 1.0, "laute": " ".join(self.wort_laute),
                         "t": round(self.t, 2), "kandidaten": [[w, round(s, 2)] for w, s in k[:2]]})
            self.vorher = name
            self.woerter.append(name)
        elif k:
            self.melden({"art": "wort", "wort": k[0][0], "sicherheit": round(k[0][1], 2),
                         "laute": " ".join(self.wort_laute), "t": round(self.t, 2),
                         "kandidaten": [[w, round(s, 2)] for w, s in k[1:]]})
            self.vorher = k[0][0]
            self.woerter.append(k[0][0])
        self.wort_laute, self.vorab_gemeldet = [], False

    def satz_ende(self):
        """Redebeitrag zu Ende: offenes Wort abschließen, Satzanfang für die Wortfolge."""
        self._wort_fertig()
        self.vorher, w, self.woerter = "<s>", self.woerter, []
        self.alt = 0
        return w
