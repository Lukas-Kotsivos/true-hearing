"""Schneckenkern (Nucleus cochlearis), erste Station im Hirnstamm.

Einsatz-Zellen (Oktopus-Zellen) melden sehr genau, wann ein Laut beginnt, auch kurze Lücken. Hier: Anstieg der
Hüllkurve je Ort, über benachbarte Orte gesammelt (Oktopus-Zellen sammeln über viele Fasern), zusammengefasst zu
einem Einsatz-Signal über alle Orte."""
import numpy as np

from ..signal import glaetten


class Schneckenkern:
    def __init__(self, rate=1000):
        self.rate = rate

    def einsaetze(self, huellen):
        """huellen (kanaele, zeit) bei self.rate -> (einsatz je Ort, einsatz gesamt 0..1)"""
        lg = np.log(huellen + 1e-4)
        kurz = glaetten(lg, 0.005, self.rate)
        lang = glaetten(lg, 0.04, self.rate)
        je_ort = np.maximum(kurz - lang, 0)
        sammel = (np.roll(je_ort, 1, 0) + je_ort + np.roll(je_ort, -1, 0)) / 3
        gesamt = sammel.mean(0)
        return sammel, (gesamt / (gesamt.max() + 1e-9)).astype(np.float32)

    def luecken(self, huellen, min_db=6.0, min_s=0.004):
        """Kurze Lücken (Stille zwischen Lauten): Zeitpunkte in Sekunden, an denen die Gesamthülle um min_db einbricht."""
        # Hohe Orte (obere Hälfte) schwingen kaum nach, darum erkennen sie Lücken am schärfsten
        hoch = huellen[huellen.shape[0] // 2:]
        e = 10 * np.log10((hoch ** 2).mean(0) + 1e-12)
        um = 10 * np.log10(glaetten((hoch ** 2).mean(0)[None], 0.03, self.rate)[0] + 1e-12)
        tief = (um - e) > min_db
        starts = np.where(np.diff(tief.astype(int)) == 1)[0]
        enden = np.where(np.diff(tief.astype(int)) == -1)[0]
        aus = []
        for s in starts:
            e2 = enden[enden > s]
            if e2.size and (e2[0] - s) / self.rate >= min_s:
                aus.append((round(s / self.rate, 3), round((e2[0] - s) / self.rate, 3)))
        return aus
