"""Linke Hörrinde: das WAS. Kurze Fenster (etwa 25 ms), Takt der Silben.

Theta-Schwinger (4 bis 8 Hz) rastet auf den Silbentakt des Sprechers ein und schneidet den Lautstrom in Silben.
Innerhalb jeder Silbe tastet der Gamma-Takt (etwa 40 Hz = 25 ms) die Laute ab (Giraud und Poeppel 2012).
Ausgabe: Silbengrenzen, Sprechtempo, Gleichmäßigkeit des Rhythmus, Pausen, feines Lautbild (24 Bänder alle 5 ms).
Die eigentlichen Wörter erkennt ein Wortfeld (Spracherkennungsmodell), das an Wortfeld angeschlossen wird.
"""
import numpy as np

from ..signal import glaetten


class ThetaSchwinger:
    """Ein Schwinger, der von Silben-Einsätzen angestoßen wird und seine Frequenz an den Sprecher anpasst."""

    def __init__(self, start_hz=5.0, tief=3.5, hoch=8.5, kopplung=0.8, lernen=0.2):
        self.f = start_hz
        self.tief, self.hoch = tief, hoch
        self.k, self.l = kopplung, lernen

    def laufen(self, einsatz, rate):
        """Läuft frei im eigenen Takt. Jeder Anstoß (Silbenkern) zieht die Phase Richtung 0 und die Frequenz
        Richtung des gerade gehörten Abstands (nur Abstände im Theta-Bereich zählen)."""
        ph, letzte, phasen = 0.0, None, np.zeros(len(einsatz), np.float32)
        for i, x in enumerate(einsatz):
            ph += 2 * np.pi * self.f / rate
            if x > 0.5:
                if letzte is not None:
                    abstand = (i - letzte) / rate
                    if 1 / self.hoch <= abstand <= 1 / self.tief:
                        self.f = float(np.clip(self.f + self.l * (1 / abstand - self.f), self.tief, self.hoch))
                letzte = i
                ph -= self.k * np.sin(ph)
            ph %= 2 * np.pi
            phasen[i] = ph
        return phasen


class RindeLinks:
    def __init__(self, huellen_rate=1000, gamma_ms=25):
        self.rate = huellen_rate
        self.gamma = gamma_ms

    def lautbild(self, huellen, baender=24, schritt_ms=5):
        """Feines Zeitbild, grobe Tonhöhe: 64 Orte zu 24 Bändern, 25-ms-Fenster, 5-ms-Schritt."""
        k = huellen.shape[0] // baender
        b = huellen[:k * baender].reshape(baender, k, -1).mean(1)
        b = glaetten(b, self.gamma / 1000 / 2, self.rate)
        return np.log(b[:, ::int(schritt_ms * self.rate / 1000)] + 1e-4)

    def silben(self, huellen, einsatz_gesamt, stimme_an=None):
        """-> dict mit silben [(start_s, ende_s)], tempo (Silben/s gesprochen), rhythmus (0..1 gleichmäßig), pausen.
        Silbenkerne = Gipfel der Sprachhülle im Silbentempo (Band 2 bis 10 Hz), mindestens 90 ms Abstand.
        Der Theta-Schwinger wird von den Kernen angestoßen und lernt den Takt des Sprechers."""
        idx = np.arange(huellen.shape[0])
        sprach = huellen[(idx > 8) & (idx < 52)].mean(0)
        lg = np.log(sprach + 1e-4)
        h = glaetten(lg[None], 0.012, self.rate)[0]
        band = h - glaetten(lg[None], 0.12, self.rate)[0]
        laut = h > (np.percentile(h, 95) - 4.0)
        if stimme_an is not None:
            laut &= stimme_an
        gipfel = np.where((band[1:-1] > band[:-2]) & (band[1:-1] >= band[2:]) & laut[1:-1]
                          & (band[1:-1] > 0.08))[0] + 1
        kerne = []
        for g in gipfel[np.argsort(-band[gipfel])]:          # stärkste zuerst, Mindestabstand 90 ms
            if all(abs(g - k) > 0.09 * self.rate for k in kerne):
                kerne.append(g)
        kerne = sorted(kerne)
        silben = []
        for i, k in enumerate(kerne):
            a = max(kerne[i - 1] if i else 0, k - int(0.2 * self.rate))
            b = min(kerne[i + 1] if i + 1 < len(kerne) else len(h) - 1, k + int(0.2 * self.rate))
            links_min = a + int(np.argmin(h[a:k + 1])) if k > a else k
            rechts_min = k + int(np.argmin(h[k:b + 1])) if b > k else k
            silben.append((round(links_min / self.rate, 3), round(rechts_min / self.rate, 3)))
        anstoss = np.zeros(len(h), np.float32)
        anstoss[kerne] = 1.0
        sch = ThetaSchwinger(kopplung=0.8, lernen=0.2)
        sch.laufen(anstoss, self.rate)
        gesprochen = max(0.2, laut.sum() / self.rate)
        abst = np.diff(kerne) / self.rate if len(kerne) > 2 else np.array([])
        abst = abst[abst < 0.6]                                # über Pausen hinweg nicht mitzählen
        rhythmus = float(np.clip(1 - abst.std() / (abst.mean() + 1e-9), 0, 1)) if abst.size > 1 else 0.0
        pausen, i, n = [], 0, len(laut)
        while i < n:
            if not laut[i]:
                j = i
                while j < n and not laut[j]:
                    j += 1
                if (j - i) > 0.15 * self.rate and i > 0 and j < n:
                    pausen.append((round(i / self.rate, 3), round((j - i) / self.rate, 3)))
                i = j
            else:
                i += 1
        return {"silben": silben, "tempo_silben_s": round(len(kerne) / gesprochen, 2), "theta_hz": round(sch.f, 2),
                "rhythmus_gleichmaessig": round(rhythmus, 3), "pausen": pausen, "gesprochen_s": round(gesprochen, 2)}
