# ===== VERBINDUNGEN (automatisch aus netz.txt, nicht von Hand ändern) =====
# Modul: Schnecke (schnecke), Stand im Hörweg: gebaut, Rechenschritt Innenohr
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (3 Modulen):
#   <- Außenohr-Filter (aussen): Ton  [Umweg der alten Anima, nicht verdrahtet]
#   <- Trommelfell und Knöchelchen (si_mittelohr): Steigbügel am ovalen Fenster  [verbunden, wirkt, Takt ton, physikalisch, 1 Kanäle, Felder schwingung]
#   <- Stimme (stimme): eigene Stimme über den Schädelknochen  [im Hörweg noch nicht angelegt]
#
# SCHICKT AN (8 Module):
#   -> Hörnerv (nerv): Frequenzbänder  [im Hörweg noch nicht angelegt]
#   -> Einsätze und Lücken (kern): Frequenzbänder, am Hörnerv vorbei  [Umweg der alten Anima, nicht verdrahtet]
#   -> Takt, Grundton, Knall (colli): Frequenzbänder, Hüllkurven  [Umweg der alten Anima, nicht verdrahtet]
#   -> Tor und Gewöhnung (thal): Hüllkurven fürs Tor  [Umweg der alten Anima, nicht verdrahtet]
#   -> Silben und Tempo (links): Hüllkurven für Silben  [Umweg der alten Anima, nicht verdrahtet]
#   -> Tonhöhe und Erregung (rechtsr): Klangfarbe  [Umweg der alten Anima, nicht verdrahtet]
#   -> Wort-Erkennung (nachbau): Lautmerkmale  [Umweg der alten Anima, nicht verdrahtet]
#   -> Frequenzkarte (si_basilar): Wanderwelle  [im Hörweg noch nicht angelegt]
#
# ------------------------------------------------------------
# Modul: Frequenzkarte (si_basilar), Stand im Hörweg: gebaut, Rechenschritt Innenohr
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (2 Modulen):
#   <- Schnecke (schnecke): Wanderwelle  [im Hörweg noch nicht angelegt]
#   <- Verstärker-Haarzellen (si_aeussere_hz): Verstärkung leiser Töne, schärfere Bänder  [verbunden, im selben Rechenschritt, Takt ton, physikalisch, 64 Kanäle, Felder verstaerkung]
#
# SCHICKT AN (2 Module):
#   -> Verstärker-Haarzellen (si_aeussere_hz): Auslenkung je Ort  [verbunden, im selben Rechenschritt, Takt ton, physikalisch, 64 Kanäle, Felder schwingung]
#   -> Hör-Sinneszellen (si_innere_hz): Auslenkung je Ort  [verbunden, im selben Rechenschritt, Takt ton, physikalisch, 64 Kanäle, Felder schwingung]
#
# ------------------------------------------------------------
# Modul: Verstärker-Haarzellen (si_aeussere_hz), Stand im Hörweg: gebaut, Rechenschritt Innenohr
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (2 Modulen):
#   <- Frequenzkarte (si_basilar): Auslenkung je Ort  [verbunden, im selben Rechenschritt, Takt ton, physikalisch, 64 Kanäle, Felder schwingung]
#   <- Ohr-Rückregler (hs_olivoc): Verstärkung herunter (mediale Rückbahn)  [verbunden, wirkt, Verzögerung 25 ms (im Rechenschritt Innenohr), Takt schnell, stellend, 1 Kanäle, Felder moc]
#
# SCHICKT AN (2 Module):
#   -> Frequenzkarte (si_basilar): Verstärkung leiser Töne, schärfere Bänder  [verbunden, im selben Rechenschritt, Takt ton, physikalisch, 64 Kanäle, Felder verstaerkung]
#   -> Lärmschmerz-Fasern (si_typ2): Zustand der Verstärker  [im Hörweg noch nicht angelegt]
#
# ------------------------------------------------------------
# Modul: Hör-Sinneszellen (si_innere_hz), Stand im Hörweg: gebaut, Rechenschritt Innenohr
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (1 Modulen):
#   <- Frequenzkarte (si_basilar): Auslenkung je Ort  [verbunden, im selben Rechenschritt, Takt ton, physikalisch, 64 Kanäle, Felder schwingung]
#
# SCHICKT AN (2 Module):
#   -> Hörnerv (nerv): Glutamat, taktgenau  [verbunden, wirkt, Takt ton, physikalisch, 64 Kanäle, Felder haarzellen]
#   -> Fasern für Lautes (si_leise): Glutamat bei lauten Tönen  [im Hörweg noch nicht angelegt]
# ===== ENDE VERBINDUNGEN =====
"""Innenohr, genauere Fassung (Stufe 1 des vollständigen Nachbaus): Rechenschritte nach Vorbild von Basilarmembran,
äußeren Haarzellen, innerer Haarzelle und der Rückmeldung aus dem Hirnstamm (medial-olivocochleäres System).

Vorbild und was hier gerechnet wird:
1. Basilarmembran: 64 Gammaton-Filter (wie in schnecke.py), Schwingung je Ort.
2. Äußere Haarzellen (Verstärker der Schnecke): leise Schwingung wird stark verstärkt, mittlere gestaucht, laute kaum.
   Gerechnet als "gebrochener Stab" (Meddis und Lopez-Poveda, DRNL): je Ort y = Vorzeichen(x) * min(a|x|, b|x|^0,25)
   plus ein linearer Weg ohne Verstärkung. Verstärkung tiefe Orte ~20 dB, hohe ~45 dB, Knick bei etwa 30 dB SPL.
3. Rückmeldung von oben (medial-olivocochleäre Fasern aus der Olive): bei anhaltendem Geräusch wird die Verstärkung
   der äußeren Haarzellen je Ort um bis zu 20 dB zurückgenommen, mit ~25 ms Verzögerung und ~100 ms Anstieg.
   Dadurch sättigen die Nervenfasern nicht im Dauerlärm und Sprachschwankungen bleiben sichtbar. Stärke von oben
   steuerbar (Aufmerksamkeit, später aus Thalamus/Hörrinde).
4. Innere Haarzelle: nur eine Richtung zählt (Gleichrichten), Tiefpass ~1 kHz (zweistufig).

Bezug: 0 dBFS Sinus = 100 dB SPL (Schalldruckpegel). Ehrlich offen: Die Abstimmschärfe hängt hier nicht vom Pegel ab
(im echten Ohr bei leisen Tönen schärfer); das bräuchte zwei Filterwege wie im vollen DRNL-Modell.
"""
import numpy as np

from ..signal import RATE, verkleinern
from .schnecke import Schnecke

SPL_BEI_0DBFS = 100.0


def _pegel_amplitude(spl_db):
    """Schalldruckpegel -> Spitzenamplitude im Signal (0 dBFS Sinus = 100 dB SPL)."""
    return 10 ** ((spl_db - SPL_BEI_0DBFS) / 20)


class FaltStrom:
    """Faltung Stück für Stück, genau gleich wie am Stück (Überlappen und Addieren, der Nachhall wird gemerkt)."""

    def __init__(self, h):
        self.h = np.asarray(h, np.float32)
        self.rest = None

    def __call__(self, x):
        n, m = x.shape[-1], self.h.shape[-1]
        if n == 0:
            return x
        N = 1 << int(np.ceil(np.log2(n + m - 1)))
        y = np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(self.h, N), N)[..., :n + m - 1]
        if self.rest is not None:
            r = self.rest.shape[-1]
            if r > y.shape[-1]:
                y = np.concatenate([y, np.zeros(y.shape[:-1] + (r - y.shape[-1],))], -1)
            y[..., :r] += self.rest
        self.rest = y[..., n:].copy()
        return y[..., :n].astype(np.float32)


def _tiefpass(zeit_s, rate):
    a = float(np.exp(-1.0 / (zeit_s * rate)))
    return ((1 - a) * a ** np.arange(int(zeit_s * rate * 7) + 1)).astype(np.float32)


class Innenohr:
    def __init__(self, rate=RATE, kanaele=64, knick_spl=30.0, stauchung=0.25, moc_max_db=20.0, moc_ab_spl=40.0,
                 moc_steigung=0.5, moc_verzoegerung_s=0.025, moc_zeit_s=0.1):
        self.rate = rate
        self.bm = Schnecke(kanaele=kanaele, rate=rate)
        self.mitten = self.bm.mitten
        okt = np.clip(np.log2(self.mitten / 250.0) / 4, 0, 1)
        self.verstaerkung_db = 20.0 + 25.0 * okt             # äußere Haarzellen: tiefe Orte weniger Verstärkung
        self.knick = _pegel_amplitude(knick_spl)
        self.c = stauchung
        self.moc_max = moc_max_db
        self.moc_ab = moc_ab_spl
        self.moc_steigung = moc_steigung
        self.ms = max(1, rate // 1000)                        # Proben je Millisekunde (Takt der Rückmeldung)
        self.moc_verz = max(1, int(moc_verzoegerung_s * 1000))
        self.moc_zeit = moc_zeit_s
        self.neu()

    def neu(self):
        """Zustand zurücksetzen (neuer Strom)."""
        self._bm = FaltStrom(self.bm.impulse)
        self._ihz1 = FaltStrom(_tiefpass(1 / (2 * np.pi * 1000), self.rate)[None])
        self._ihz2 = FaltStrom(_tiefpass(1 / (2 * np.pi * 1000), self.rate)[None])
        self._moc_glatt = FaltStrom(_tiefpass(self.moc_zeit, 1000)[None])
        self._ms_rest = np.zeros((len(self.mitten), 0), np.float32)    # angefangene Millisekunde
        self._d_ms = np.zeros((len(self.mitten), self.moc_verz), np.float32)   # Dämpfung je ms, verzögert
        self._basis = 0
        self._n = 0                                                    # bisher gehörte Proben

    def _moc(self, bm, staerke):
        """Dämpfung der äußeren Haarzellen in dB je Ort und Probe. Antrieb: Pegel der Schwingung, über Nachbarorte
        gesammelt (die Rückmeldefasern sind breiter abgestimmt), geglättet, 25 ms verzögert."""
        C, n = bm.shape
        q = np.concatenate([self._ms_rest, bm.astype(np.float32) ** 2], 1)
        volle = q.shape[1] // self.ms
        self._ms_rest = q[:, volle * self.ms:]
        if volle:
            leist = q[:, :volle * self.ms].reshape(C, volle, self.ms).mean(2) * 2
            k = np.ones(7, np.float32) / 7
            leist = np.apply_along_axis(lambda v: np.convolve(v, k, "same"), 0, leist)
            pegel = 10 * np.log10(np.maximum(self._moc_glatt(leist), 1e-12)) + SPL_BEI_0DBFS
            d = np.clip((pegel - self.moc_ab) * self.moc_steigung, 0, self.moc_max)
            self._d_ms = np.concatenate([self._d_ms, d.astype(np.float32)], 1)
        # Probe i (gesamt) gehört zur Millisekunde i // ms; _d_ms[k] gilt für Millisekunde _basis + k
        # (die Dämpfung dafür wurde moc_verz ms vorher berechnet)
        d = self._d_ms[:, (self._n + np.arange(n)) // self.ms - self._basis]
        neue_basis = (self._n + n) // self.ms
        self._d_ms = self._d_ms[:, neue_basis - self._basis:]
        self._basis = neue_basis
        return d * float(np.clip(staerke, 0, 2))

    def aeussere_haarzellen(self, bm, daempfung_db=None):
        """Gebrochener Stab je Ort: leise linear verstärkt, ab dem Knick gestaucht, dazu der lineare Weg."""
        a = 10 ** (self.verstaerkung_db / 20)[:, None]
        if daempfung_db is not None:
            a = a * 10 ** (-daempfung_db / 20)
        b = a * self.knick ** (1 - self.c)
        betrag = np.abs(bm)
        nl = np.minimum(a * betrag, b * betrag ** self.c)
        return (np.sign(bm) * nl + bm).astype(np.float32)

    def __call__(self, y, moc=1.0, mit_teilen=False):
        """Ein Stück Schwingung (proben,) -> Rezeptorsignal der inneren Haarzellen (kanaele, proben).
        Stück für Stück aufrufen ergibt genau dasselbe wie einmal am Stück (Zustand bleibt, neu() setzt zurück).
        moc: Stärke der Rückmeldung von oben (0 = aus, 1 = normal, bis 2 = volle Aufmerksamkeit im Lärm)."""
        y = np.asarray(y, np.float32).ravel()
        C = len(self.mitten)
        bm = self._bm(np.broadcast_to(y, (C, y.size)))
        d = self._moc(bm, moc)
        v = self.aeussere_haarzellen(bm, d)
        ihz = self._ihz2(self._ihz1(np.maximum(v, 0)))          # innere Haarzellen: gleichrichten, Tiefpass ~1 kHz
        self._n += y.size
        if mit_teilen:
            return ihz, {"basilarmembran": bm, "moc_db": d, "verstaerkt": v}
        return ihz

    def basilarmembran(self, y):
        """Nur die Filterbank, ohne Zustand (für Prüfungen)."""
        return self.bm.basilarmembran(y)

    @staticmethod
    def huellen(ihz, rate=RATE, ziel_rate=1000):
        return verkleinern(ihz, rate // ziel_rate)
