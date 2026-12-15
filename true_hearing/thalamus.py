"""Thalamus, Hör-Umschaltstelle (Corpus geniculatum mediale).

Funktion, nicht Aufbau:
1. Tor: Was zur Hörrinde durchkommt, hängt von der Aufmerksamkeit ab (0 = abgeschirmt, 1 = volle Zuwendung).
2. Gewöhnung: Ein Geräusch, das immer gleich wiederkehrt (Kühlschrank, Lüfter), wird schwächer weitergegeben.
   Ein neues Geräusch kommt voll durch.
3. Schneller Nebenweg zum Mandelkern (Angst- und Schreckzentrum, LeDoux): Knall und sehr Lautes gehen sofort
   an einen Rückruf, bevor die Hörrinde fertig ist.
"""
import numpy as np


class Thalamus:
    def __init__(self, gewoehnung_rate=0.25, vergessen=0.02, gleich=0.92, mandelkern=None):
        self.aufmerksamkeit = 1.0
        self.bekannt = []            # [(muster, staerke)]
        self.rate = gewoehnung_rate
        self.vergessen = vergessen
        self.gleich = gleich
        self.mandelkern = mandelkern or (lambda ereignis: None)

    def muster(self, huellen):
        """Grobes Klangmuster: mittlere Lautstärke je Ort (welche Tonhöhen klingen), normiert."""
        m = np.log(huellen.mean(1) + 1e-4)
        m = m - m.mean()
        return m / (np.linalg.norm(m) + 1e-9)

    def tor(self, huellen):
        """-> Durchlass 0..1 für diese Aufnahme. Lernt mit (Gewöhnung)."""
        v = self.muster(huellen)
        gewohnt = 0.0
        treffer = None
        for i, (m, s) in enumerate(self.bekannt):
            if float(np.dot(m, v)) >= self.gleich and s > gewohnt:
                gewohnt, treffer = s, i
        self.bekannt = [(m, s * (1 - self.vergessen)) for m, s in self.bekannt]
        if treffer is None:
            self.bekannt.append((v, self.rate))
            self.bekannt = self.bekannt[-200:]
        else:
            m, s = self.bekannt[treffer]
            self.bekannt[treffer] = (0.9 * m + 0.1 * v, min(0.9, s + self.rate * (1 - s)))
        return float(self.aufmerksamkeit * (1 - gewohnt))

    def nebenweg(self, schreck_zeiten, lautheit_dbfs):
        ereignis = None
        if schreck_zeiten:
            ereignis = {"art": "knall", "zeiten_s": schreck_zeiten, "lautheit_dbfs": round(float(lautheit_dbfs), 1)}
        elif lautheit_dbfs > -6:
            ereignis = {"art": "sehr_laut", "zeiten_s": [], "lautheit_dbfs": round(float(lautheit_dbfs), 1)}
        if ereignis:
            self.mandelkern(ereignis)
        return ereignis
