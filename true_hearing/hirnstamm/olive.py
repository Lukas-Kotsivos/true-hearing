"""Obere Olive: Richtungshören aus zwei Ohren.

Zeitunterschied (bis etwa 0,7 ms bei Menschen, gemessen von Zellen, die wie eine Verzögerungsleitung angeordnet sind,
Jeffress-Modell) und Lautstärkeunterschied (Kopfschatten bei hohen Tönen). Braucht ZWEI Mikrofone mit Abstand.
Mit einem Mikrofon liefert die Olive nichts (ehrlich leer)."""
import numpy as np

from ..signal import RATE


class Olive:
    def __init__(self, rate=RATE, abstand_m=0.18, schall_m_s=343.0):
        self.rate = rate
        self.max_verz = abstand_m / schall_m_s

    def richtung(self, links, rechts):
        """Zwei Kanäle -> {'winkel_grad': -90 (links) .. 90 (rechts), 'zeit_ms', 'pegel_db'} oder None."""
        if links is None or rechts is None:
            return None
        l = np.asarray(links, np.float32)
        r = np.asarray(rechts, np.float32)
        n = min(l.size, r.size)
        if n < self.rate // 50:
            return None
        l, r = l[:n], r[:n]
        N = 1 << int(np.ceil(np.log2(2 * n)))
        L, R = np.fft.rfft(l, N), np.fft.rfft(r, N)
        kreuz = L * np.conj(R)
        kk = np.fft.irfft(kreuz / (np.abs(kreuz) + 1e-9), N)       # Phasen-Kreuzkorrelation, robust gegen Hall
        m = int(np.ceil(self.max_verz * self.rate)) + 1
        bereich = np.concatenate([kk[-m:], kk[:m + 1]])
        lag = int(np.argmax(bereich)) - m
        zeit = -lag / self.rate                                          # >0: rechts hört später -> Quelle links
        winkel = float(np.degrees(np.arcsin(np.clip(-zeit / self.max_verz, -1, 1))))
        pegel = float(10 * np.log10((r ** 2).mean() + 1e-12) - 10 * np.log10((l ** 2).mean() + 1e-12))
        return {"winkel_grad": round(winkel, 1), "zeit_ms": round(zeit * 1000, 3), "pegel_db": round(pegel, 2)}
