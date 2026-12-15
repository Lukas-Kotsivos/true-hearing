"""Unterer Hügel (Colliculus inferior) im Mittelhirn.

1. Modulationsfilter: Zellen sind auf bestimmte Schwankungstempi der Hüllkurve abgestimmt (langsam = Silben und Takt,
   schnell = Rauheit). Hier Bänder um 2, 4, 8, 16, 32, 64 Hz.
2. Tonhöhe aus dem Zeitmuster: Nervenfasern feuern im Takt der Schwingung. Sammelt man über alle Orte die
   Selbstähnlichkeit (Summen-Autokorrelation, Meddis und O'Mard), ergibt sich die Periode = Grundton.
3. Schreckreflex: plötzlicher, breiter, lauter Einsatz -> sofortige Meldung (der kürzeste Weg, wenige ms).
"""
import numpy as np

from ..signal import RATE

MOD_BAENDER = (2, 4, 8, 16, 32, 64)


class Colliculus:
    def __init__(self, rate=RATE, huellen_rate=1000):
        self.rate = rate
        self.h_rate = huellen_rate

    def modulation(self, huellen):
        """Stärke je Modulationsband über die ganze Aufnahme: {Hz: Anteil}. Zeigt, ob Silbentakt (4 Hz) oder Rauheit."""
        x = np.log(huellen + 1e-4)
        x = x - x.mean(1, keepdims=True)
        S = (np.abs(np.fft.rfft(x, axis=1)) ** 2).mean(0)
        f = np.fft.rfftfreq(x.shape[1], 1 / self.h_rate)
        aus = {}
        for m in MOD_BAENDER:
            sel = (f >= m / np.sqrt(2)) & (f < m * np.sqrt(2))
            aus[m] = float(S[sel].sum())
        ges = sum(aus.values()) + 1e-12
        return {m: round(v / ges, 4) for m, v in aus.items()}

    def periodizitaet(self, haarzellen, fenster_s=0.04, schritt_s=0.01, tief=70.0, hoch=600.0):
        """Summen-Autokorrelation je Fenster -> (zeiten_s, grundton_hz (0 = keiner), klarheit 0..1)."""
        w = int(fenster_s * self.rate)
        s = int(schritt_s * self.rate)
        n = haarzellen.shape[1]
        if n < w:
            return np.zeros(0), np.zeros(0), np.zeros(0)
        starts = np.arange(0, n - w + 1, s)
        lo, hi = int(self.rate / hoch), int(self.rate / tief)
        hann = np.hanning(w).astype(np.float32)
        f0 = np.zeros(len(starts), np.float32)
        klar = np.zeros(len(starts), np.float32)
        N = 1 << int(np.ceil(np.log2(2 * w)))
        for a in range(0, len(starts), 64):
            idx = starts[a:a + 64]
            fr = np.stack([haarzellen[:, i:i + w] for i in idx])             # (b, kanaele, w)
            fr = (fr - fr.mean(-1, keepdims=True)) * hann
            P = (np.abs(np.fft.rfft(fr, N, axis=-1)) ** 2).sum(1)            # Summe der Leistungsspektren = SACF
            ak = np.fft.irfft(P, N, axis=-1)[:, :w]
            ak = ak / (ak[:, :1] + 1e-12)
            b = ak[:, lo:hi]
            k = b.argmax(1)
            wert = b[np.arange(len(k)), k]
            # feine Lage per Parabel
            kk = np.clip(k, 1, b.shape[1] - 2)
            y0, y1, y2 = b[np.arange(len(kk)), kk - 1], b[np.arange(len(kk)), kk], b[np.arange(len(kk)), kk + 1]
            d = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2 + 1e-12)
            per = (kk + lo + np.clip(d, -1, 1)) / self.rate
            f0[a:a + len(idx)] = np.where(wert > 0.3, 1 / per, 0)
            klar[a:a + len(idx)] = np.clip(wert, 0, 1)
        return (starts + w / 2) / self.rate, f0, klar

    def schreck(self, huellen, sprung_db=18.0, breite=0.6):
        """Zeitpunkte (s) plötzlicher lauter Einsätze: in 10 ms um sprung_db lauter, auf mindestens breite Anteil der Orte."""
        d = 20 * np.log10(huellen + 1e-4)
        k = int(0.01 * self.h_rate)
        if d.shape[1] <= k:
            return []
        sprung = d[:, k:] - d[:, :-k]
        breit = (sprung > sprung_db).mean(0) >= breite
        t = np.where(np.diff(np.concatenate([[0], breit.astype(int)])) == 1)[0]
        return [round((i + k) / self.h_rate, 3) for i in t]
