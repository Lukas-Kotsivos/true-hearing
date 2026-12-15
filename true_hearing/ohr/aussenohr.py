"""Außen- und Mittelohr.

Gehörgang: ein etwa 2,5 cm langes Rohr, schwingt bei rund 3 kHz mit und hebt 2 bis 5 kHz um bis zu 10 bis 15 dB an.
Mittelohr: überträgt mittlere Töne am besten, ganz tiefe und ganz hohe schwächer.
Stapedius-Reflex: ein winziger Muskel spannt sich bei sehr lauten Tönen an und dämpft um bis zu etwa 15 dB,
mit einer Verzögerung von rund 50 bis 100 ms. Hier: Lautstärke über 250 ms gemessen, Dämpfung weich ab -12 dBFS.
"""
import numpy as np

from ..signal import RATE, glaetten, db


class Aussenohr:
    def __init__(self, rate=RATE, resonanz_hz=3000.0, resonanz_db=10.0, reflex_ab_dbfs=-12.0, reflex_max_db=15.0):
        self.rate = rate
        self.resonanz_hz = resonanz_hz
        self.resonanz_db = resonanz_db
        self.reflex_ab = reflex_ab_dbfs
        self.reflex_max = reflex_max_db

    def frequenzgang(self, f):
        """Verstärkung in dB je Frequenz: Gehörgang-Resonanz (breite Glocke in Oktaven) + Mittelohr-Bandpass."""
        okt = np.log2(np.maximum(f, 1.0) / self.resonanz_hz)
        gehoergang = self.resonanz_db * np.exp(-0.5 * (okt / 0.6) ** 2)
        mittelohr = -6 * np.log2(1 + (300.0 / np.maximum(f, 1.0)) ** 2) / 2 - 6 * np.log2(1 + (f / 9000.0) ** 4) / 2
        return gehoergang + mittelohr

    def __call__(self, y):
        y = np.asarray(y, dtype=np.float32)
        if y.size == 0:
            return y
        Y = np.fft.rfft(y)
        f = np.fft.rfftfreq(y.size, 1 / self.rate)
        y = np.fft.irfft(Y * 10 ** (self.frequenzgang(f) / 20), y.size).astype(np.float32)
        # Stapedius-Reflex
        pegel = db(glaetten(y ** 2, 0.25, self.rate))
        verz = int(0.06 * self.rate)
        pegel = np.concatenate([np.full(verz, pegel[0] if pegel.size else -100.0), pegel[:-verz] if verz < pegel.size else pegel[:0]])[: y.size]
        ueber = np.clip(pegel - self.reflex_ab, 0, None)
        daempf = -np.minimum(self.reflex_max, 0.8 * ueber)
        return (y * 10 ** (daempf / 20)).astype(np.float32)
