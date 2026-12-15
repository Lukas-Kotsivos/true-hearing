"""Rechte Hörrinde: das WIE. Lange Fenster (150 bis 300 ms), feine Tonhöhe.

Grundton (aus der Periodizität im Hirnstamm) über lange Fenster geglättet -> sehr genaue Tonhöhe.
Daraus: Satzmelodie (steigt am Ende = Frage), Tonhöhen-Spanne (lebhaft oder flach), Melodie als Noten und
Intervallfolge, Klangfarbe (Form der Lautstärke über die Orte, ohne Gesamtlautstärke), Lautheit, Erregung.
KEIN Sprachmodell, KEIN Wortsinn.
"""
import numpy as np

from ..signal import halbtoene


class RindeRechts:
    def __init__(self, fenster_s=0.2, schritt_s=0.01):
        self.fenster = fenster_s
        self.schritt = schritt_s

    def tonhoehe_lang(self, f0, klar):
        """Glättet den Grundton über das lange Fenster (Median der stimmhaften Werte)."""
        k = max(1, int(self.fenster / self.schritt / 2))
        st = np.where(f0 > 0, halbtoene(f0), np.nan)
        aus = np.full_like(st, np.nan)
        for i in range(len(st)):
            seg = st[max(0, i - k): i + k + 1]
            seg = seg[np.isfinite(seg)]
            if seg.size >= max(2, k // 2) and np.isfinite(st[i]):
                aus[i] = np.median(seg)
        return aus

    def satzmelodie(self, st):
        """st: Halbtöne je Schritt (nan = stimmlos). -> Spanne, Verlauf, Ende steigend (Frage) oder fallend."""
        ok = np.isfinite(st)
        if ok.sum() < 10:
            return {"spanne_halbtoene": 0.0, "ende": "unklar", "ende_halbtoene": 0.0, "mittel_hz": 0.0}
        werte = st[ok]
        zeiten = np.where(ok)[0]
        letzte = werte[zeiten >= zeiten[-1] - int(0.4 / self.schritt)]
        davor = werte[(zeiten < zeiten[-1] - int(0.4 / self.schritt)) & (zeiten >= zeiten[-1] - int(1.2 / self.schritt))]
        ende = float(np.median(letzte[-max(3, len(letzte) // 3):]) - (np.median(davor) if davor.size else np.median(letzte)))
        return {"spanne_halbtoene": round(float(np.percentile(werte, 90) - np.percentile(werte, 10)), 2),
                "ende": "steigend" if ende > 1.5 else ("fallend" if ende < -1.5 else "gleich"),
                "ende_halbtoene": round(ende, 2),
                "mittel_hz": round(float(440 * 2 ** ((np.median(werte) - 69) / 12)), 1)}

    def melodie(self, st, min_dauer_s=0.08):
        """Noten (ganze Halbtöne) mit Dauer und die Intervallfolge (Melodie unabhängig von der Tonart)."""
        noten, i, n = [], 0, len(st)
        while i < n:
            if not np.isfinite(st[i]):
                i += 1
                continue
            j = i
            while j + 1 < n and np.isfinite(st[j + 1]) and abs(st[j + 1] - np.median(st[i:j + 1])) < 0.6:
                j += 1
            if (j - i + 1) * self.schritt >= min_dauer_s:
                noten.append({"halbton": round(float(np.median(st[i:j + 1])), 2), "start_s": round(i * self.schritt, 2),
                              "dauer_s": round((j - i + 1) * self.schritt, 2)})
            i = j + 1
        intervalle = [int(round(b["halbton"] - a["halbton"])) for a, b in zip(noten[:-1], noten[1:])]
        return {"noten": noten, "intervalle": intervalle}

    @staticmethod
    def klangfarbe(huellen):
        """Form der Lautstärke über die Orte (wie hell, dunkel, rau), Lautstärke heraus. Länge 16, normiert."""
        m = np.log(huellen.mean(1) + 1e-4)
        k = len(m) // 16
        m = m[:16 * k].reshape(16, k).mean(1)
        m = m - m.mean()
        return (m / (np.linalg.norm(m) + 1e-9)).astype(np.float32)
