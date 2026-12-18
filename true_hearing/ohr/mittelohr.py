# ===== VERBINDUNGEN (automatisch aus netz.txt, nicht von Hand ändern) =====
# Modul: Außenohr-Filter (aussen), Stand im Hörweg: gebaut, Rechenschritt Mittelohr
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (1 Modulen):
#   <- Mikrofon (mikro): Ton  [verbunden, wirkt, Takt ton, physikalisch, 1 Kanäle, Felder ton]
#
# SCHICKT AN (2 Module):
#   -> Schnecke (schnecke): Ton  [Umweg der alten Anima, nicht verdrahtet]
#   -> Trommelfell und Knöchelchen (si_mittelohr): Schall am Trommelfell  [verbunden, im selben Rechenschritt, Takt ton, physikalisch, 1 Kanäle, Felder ton]
#
# ------------------------------------------------------------
# Modul: Trommelfell und Knöchelchen (si_mittelohr), Stand im Hörweg: gebaut, Rechenschritt Mittelohr
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (2 Modulen):
#   <- Außenohr-Filter (aussen): Schall am Trommelfell  [verbunden, im selben Rechenschritt, Takt ton, physikalisch, 1 Kanäle, Felder ton]
#   <- Mittelohr-Dämpfer (si_ohrmuskeln): Lautes und eigene Stimme dämpfen  [im Hörweg noch nicht angelegt, Verzögerung laut Karte Reflex nach etwa 25 bis 100 ms, beim Sprechen schon vorher]
#
# SCHICKT AN (1 Module):
#   -> Schnecke (schnecke): Steigbügel am ovalen Fenster  [verbunden, wirkt, Takt ton, physikalisch, 1 Kanäle, Felder schwingung]
#
# ------------------------------------------------------------
# Modul: Mittelohr-Dämpfer (si_ohrmuskeln), Stand im Hörweg: gebaut, Rechenschritt Mittelohr
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (2 Modulen):
#   <- Gesichtskern (hs_facialis): Steigbügelmuskel spannen  [verbunden, wirkt, Verzögerung 60 ms (im Rechenschritt Mittelohr), Takt schnell, stellend, 1 Kanäle, Felder reflex]
#   <- Kieferkern (hs_trigmot): Trommelfellspanner  [im Hörweg noch nicht angelegt]
#
# SCHICKT AN (1 Module):
#   -> Trommelfell und Knöchelchen (si_mittelohr): Lautes und eigene Stimme dämpfen  [im Hörweg noch nicht angelegt, Verzögerung laut Karte Reflex nach etwa 25 bis 100 ms, beim Sprechen schon vorher]
# ===== ENDE VERBINDUNGEN =====
"""Klangfilter am Eingang, Stück für Stück (Stufe 1 des vollständigen Nachbaus).

Vorbild: Gehörgang (Rohr von ~2,5 cm, schwingt bei ~3 kHz mit, hebt 2 bis 5 kHz um ~10 dB an), Mittelohr
(Gehörknöchelchen, übertragen mittlere Töne am besten) und Steigbügelreflex (ein Muskel dämpft sehr Lautes um bis
zu ~15 dB, ~60 ms verzögert, gesteuert aus dem Hirnstamm).

Gerechnet: Der Frequenzgang aus aussenohr.py als kurzer Filter mit minimaler Laufzeit (wie ein echtes Rohr: keine
Vorwegnahme), dann der Reflex als Dämpfung aus dem Pegel der letzten ~250 ms. Stück für Stück genau gleich wie am Stück.
"""
import numpy as np

from ..signal import RATE
from .aussenohr import Aussenohr
from .innenohr import FaltStrom, _tiefpass


def _minimalphasig(betrag_db, n):
    """Filter mit gegebenem Betragsgang und minimaler Verzögerung (über das Cepstrum)."""
    log_betrag = np.log(10 ** (np.asarray(betrag_db) / 20) + 1e-9)
    c = np.fft.irfft(log_betrag, n)
    f = np.zeros(n)
    f[0] = 1
    f[1:n // 2] = 2
    f[n // 2] = 1
    h = np.fft.irfft(np.exp(np.fft.rfft(c * f, n)), n)
    return h[: n // 2].astype(np.float32)


class Mittelohr:
    def __init__(self, rate=RATE, laenge=512, reflex_ab_dbfs=-12.0, reflex_max_db=15.0, reflex_verz_s=0.06):
        self.rate = rate
        vorbild = Aussenohr(rate, reflex_ab_dbfs=reflex_ab_dbfs, reflex_max_db=reflex_max_db)
        f = np.fft.rfftfreq(laenge, 1 / rate)
        self.h = _minimalphasig(vorbild.frequenzgang(f), laenge)
        self.reflex_ab = reflex_ab_dbfs
        self.reflex_max = reflex_max_db
        self.ms = max(1, rate // 1000)
        self.verz = int(reflex_verz_s * 1000)
        self.neu()

    def neu(self):
        self._filter = FaltStrom(self.h[None])
        self._glatt = FaltStrom(_tiefpass(0.25, 1000)[None])
        self._rest = np.zeros(0, np.float32)
        self._d_ms = np.zeros(self.verz, np.float32)
        self._basis = 0
        self._n = 0

    def __call__(self, y, reflex_oben=1.0):
        """Ein Stück Mikrofonton -> Schwingung am ovalen Fenster (Eingang des Innenohrs).
        reflex_oben: Stärke des Reflexes von oben (0 = aus, 1 = normal)."""
        y = np.asarray(y, np.float32).ravel()
        n = y.size
        if n == 0:
            return y
        x = self._filter(y[None])[0]
        q = np.concatenate([self._rest, x ** 2])
        volle = q.size // self.ms
        self._rest = q[volle * self.ms:]
        if volle:
            leist = q[:volle * self.ms].reshape(volle, self.ms).mean(1)
            pegel = 10 * np.log10(np.maximum(self._glatt(leist[None])[0], 1e-10))
            d = -np.minimum(self.reflex_max, 0.8 * np.clip(pegel - self.reflex_ab, 0, None))
            self._d_ms = np.concatenate([self._d_ms, d.astype(np.float32)])
        idx = (self._n + np.arange(n)) // self.ms - self._basis      # _d_ms[k] gilt für Millisekunde _basis + k
        d = self._d_ms[idx] * float(np.clip(reflex_oben, 0, 1))
        self._n += n
        neue_basis = self._n // self.ms
        self._d_ms = self._d_ms[neue_basis - self._basis:]
        self._basis = neue_basis
        self.letzte_daempfung_db = float(d[-1])
        return (x * 10 ** (d / 20)).astype(np.float32)
