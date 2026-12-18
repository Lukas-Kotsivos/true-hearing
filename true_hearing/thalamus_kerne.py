"""Hör-Thalamus (Corpus geniculatum mediale), Stufe 5 des vollständigen Nachbaus: Rechenschritte nach Vorbild der
letzten Umschaltstelle vor der Hörrinde.

Vorbild und was gerechnet wird:
- Hauptkern (ventral): reicht das Klangprofil Ort für Ort an die primäre Hörrinde weiter. Was durchkommt, regelt ein
  Tor, das die Aufmerksamkeit (über den Netzkern des Thalamus) und der Wachzustand stellen; im Schlaf geht fast nichts
  durch. Gerechnet: Profil mal Tor (Aufmerksamkeit 0..2, wach 0..1).
- Gewöhnung an Wiederholtes (reizspezifische Anpassung): Ein Ton, der immer wieder kommt, wird je Ort schwächer
  weitergegeben, ein abweichender kommt voll durch (so fällt ein neues Geräusch auf). Gerechnet: je Ort ein langsamer
  Speicher (~2 s) der jüngsten Aktivität, der die Weitergabe dämpft.
- Nebenkerne (dorsal und medial): breit abgestimmt, sammeln über alle Orte. Der mediale Teil schickt einen schnellen
  Weg direkt an den Mandelkern (LeDoux): plötzlich, laut, breit = Meldung nach ~20-30 ms, noch bevor die Hörrinde
  etwas verstanden hat. Dieser Weg ist nicht vom Tor abhängig (auch abgelenkt oder schlafend schreckt man auf).
- Rückmeldung von der Hörrinde (Schicht 6): Verstärkung je Ort (Steckplatz, bis dahin 1).
"""
import numpy as np


class Thalamus:
    def __init__(self, takt=1000, gewoehnung_s=2.0, gewoehnung_staerke=0.8):
        self.takt = takt
        self.a = float(np.exp(-1.0 / (gewoehnung_s * takt)))
        self.g = gewoehnung_staerke
        self.a_kurz = float(np.exp(-1.0 / (0.005 * takt)))
        self.neu()

    def neu(self):
        self._speicher = None
        self._einsatz_kurz = 0.0

    def __call__(self, profil, einsatz=None, aufmerksamkeit=1.0, wach=1.0, rinde_verstaerkung=None, lautheit=None,
                 modulation=None, tonhoehe=None, seite=None):
        """profil (orte, ms) 0..1 vom Hügel, einsatz (orte, ms) erste Einsätze.
        -> {"an_rinde": (orte, ms) 0..1, "neuheit": (ms,) wie neu das Gehörte ist 0..1,
            "schnellweg": (ms,) Meldung an den Mandelkern 0..1}"""
        C, n = profil.shape
        s = np.zeros(C, np.float32) if self._speicher is None else self._speicher
        weiter = np.empty_like(profil)
        for t in range(n):                       # 1 kHz, Schleife über Millisekunden
            weiter[:, t] = profil[:, t] * (1 - self.g * np.clip(s, 0, 1))
            s = s * self.a + (1 - self.a) * profil[:, t] * 12     # nach wenigen Wiederholungen deutlich gewöhnt
        self._speicher = s
        tor = float(np.clip(aufmerksamkeit, 0, 2)) * float(np.clip(wach, 0, 1))
        an_rinde = weiter * min(tor, 1.5)
        if rinde_verstaerkung is not None:
            an_rinde = an_rinde * np.asarray(rinde_verstaerkung, np.float32)[:, None]
        neuheit = weiter.mean(0) / np.maximum(profil.mean(0), 1e-3)
        schnell = np.zeros(n, np.float32)
        if einsatz is not None and lautheit is not None:
            breit = einsatz.mean(0)              # über alle Orte: breiter, plötzlicher Einsatz ...
            e = self._einsatz_kurz
            for t in range(n):                   # ... kurz gemerkt (~5 ms), denn die Lautheit steigt etwas später
                e = max(e * self.a_kurz, float(breit[t]))
                schnell[t] = np.clip((e - 0.15) / 0.25, 0, 1) * np.clip((lautheit[t] - 0.4) / 0.3, 0, 1)
            self._einsatz_kurz = e
        # Schwankungstempo, Tonhöhe und Richtung gehen über die Nebenkerne mit durchs Tor
        if modulation is not None:
            modulation = (modulation * min(tor, 1.5)).astype(np.float32)
        return {"an_rinde": np.clip(an_rinde, 0, 1).astype(np.float32), "neuheit": np.clip(neuheit, 0, 1).astype(np.float32),
                "schnellweg": schnell.astype(np.float32), "modulation": modulation, "tonhoehe": tonhoehe, "seite": seite}
