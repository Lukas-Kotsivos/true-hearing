"""Innenohr (Schnecke, lateinisch Cochlea).

Die Basilarmembran schwingt je nach Tonhöhe an einer anderen Stelle (vorne hoch, hinten tief). Jede Stelle wirkt wie ein
Filter. Das Standardmodell der Hörforschung dafür ist der Gammaton-Filter (Patterson), Breite nach ERB (Glasberg und Moore:
so breit, wie das menschliche Ohr an dieser Stelle Töne trennt). 64 Orte von 80 Hz bis 7,6 kHz.

Innere Haarzellen (etwa 3.500 je Ohr) wandeln Schwingung in Nervenreize: nur eine Richtung zählt (Gleichrichten), laute
Töne werden gestaucht, sehr schnelle Schwankungen über etwa 1 kHz kann die Zelle nicht mehr nachzeichnen.
Äußere Haarzellen (etwa 12.000) verstärken leise Töne und regeln bei Lautem herunter: hier eine langsame Regelung je Ort.
Genauer wäre CARFAC v2 (Lyon, Google), das als Ersatz in diese Stelle passt.
"""
import numpy as np

from ..signal import RATE, falten, glaetten, verkleinern


def erb_mitten(n=64, tief=80.0, hoch=7600.0):
    e = np.linspace(21.4 * np.log10(1 + 0.00437 * tief), 21.4 * np.log10(1 + 0.00437 * hoch), n)
    return (10 ** (e / 21.4) - 1) / 0.00437


def gammaton_impuls(f, rate=RATE, ordnung=4, dauer_s=None):
    erb = 24.7 * (4.37 * f / 1000 + 1)
    b = 1.019 * erb
    dauer_s = dauer_s or min(0.06, 4.0 / b + 0.004)
    t = np.arange(int(dauer_s * rate)) / rate
    g = t ** (ordnung - 1) * np.exp(-2 * np.pi * b * t) * np.cos(2 * np.pi * f * t)
    # Verstärkung 1 bei der Mittenfrequenz
    G = np.abs(np.sum(g * np.exp(-2j * np.pi * f * t)))
    return (g / (G + 1e-12)).astype(np.float32)


class Schnecke:
    def __init__(self, kanaele=64, tief=80.0, hoch=7600.0, rate=RATE, stauchung=0.3, regel_zeit_s=0.05):
        self.rate = rate
        self.mitten = erb_mitten(kanaele, tief, hoch)
        laenge = max(len(gammaton_impuls(f, rate)) for f in self.mitten)
        self.impulse = np.zeros((kanaele, laenge), dtype=np.float32)
        for i, f in enumerate(self.mitten):
            g = gammaton_impuls(f, rate)
            self.impulse[i, :len(g)] = g
        self.stauchung = stauchung
        self.regel_zeit = regel_zeit_s

    def basilarmembran(self, y):
        """Schwingung je Ort: (kanaele, proben)."""
        y = np.asarray(y, dtype=np.float32)
        return falten(np.broadcast_to(y, (len(self.mitten), y.size)), self.impulse)

    def haarzellen(self, bm):
        """Innere Haarzellen: gleichrichten, stauchen, Tiefpass ~1 kHz. Äußere: langsame Regelung je Ort."""
        hz = np.maximum(bm, 0) ** self.stauchung
        hz = glaetten(hz, 1 / (2 * np.pi * 1000), self.rate)
        pegel = glaetten(hz, self.regel_zeit, self.rate)
        nachbarn = (np.roll(pegel, 1, 0) + pegel + np.roll(pegel, -1, 0)) / 3
        return (hz / (0.05 + nachbarn)).astype(np.float32)

    def __call__(self, y):
        return self.haarzellen(self.basilarmembran(y))

    @staticmethod
    def huellen(hz, rate=RATE, ziel_rate=1000):
        """Hüllkurven je Ort (gemittelte Haarzellen-Aktivität) bei ziel_rate."""
        return verkleinern(hz, rate // ziel_rate)
