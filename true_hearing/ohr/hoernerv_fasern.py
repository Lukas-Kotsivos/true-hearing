# ===== VERBINDUNGEN (automatisch aus netz.txt, nicht von Hand ändern) =====
# Modul: Hörnerv (nerv), Stand im Hörweg: gebaut, Rechenschritt Hoerfasern
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (3 Modulen):
#   <- Schnecke (schnecke): Frequenzbänder  [im Hörweg noch nicht angelegt]
#   <- Hör-Sinneszellen (si_innere_hz): Glutamat, taktgenau  [verbunden, wirkt, Takt ton, physikalisch, 64 Kanäle, Felder haarzellen]
#   <- Ohr-Rückregler (hs_olivoc): Hörnervenfasern unter den inneren Haarzellen einstellen (laterale Rückbahn)  [im Hörweg noch nicht angelegt]
#
# SCHICKT AN (3 Module):
#   -> Einsätze und Lücken (kern): Feuerraten  [verbunden, wirkt, Takt ton, physikalisch, 64 Kanäle, Felder hoch]
#   -> Takt, Grundton, Knall (colli): Feuerraten  [im Hörweg noch nicht angelegt]
#   -> Klangfarbe und Eigengeräusch (hs_dcn): Feuerraten  [verbunden, wirkt, Takt ton, physikalisch, 64 Kanäle, Felder hoch]
#
# ------------------------------------------------------------
# Modul: Hörnervfasern mittlerer Grundaktivität (si_nerv_mittel), Stand im Hörweg: gebaut, Rechenschritt Hoerfasern
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (0 Modulen):
#
# SCHICKT AN (1 Module):
#   -> Einsätze und Lücken (kern): Fasern mittlerer Grundaktivität  [verbunden, wirkt, fehlt noch in netz.txt, Takt ton, physikalisch, 64 Kanäle, Felder mittel]
#
# ------------------------------------------------------------
# Modul: Fasern für Lautes (si_leise), Stand im Hörweg: gebaut, Rechenschritt Hoerfasern
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (2 Modulen):
#   <- Hör-Sinneszellen (si_innere_hz): Glutamat bei lauten Tönen  [im Hörweg noch nicht angelegt]
#   <- Ohr-Rückregler (hs_olivoc): Fasern für Lautes einstellen (laterale Rückbahn)  [im Hörweg noch nicht angelegt]
#
# SCHICKT AN (2 Module):
#   -> Einsätze und Lücken (kern): Feuerraten bei lauten Tönen und Lärm  [verbunden, wirkt, Takt ton, physikalisch, 64 Kanäle, Felder niedrig]
#   -> Klangfarbe und Eigengeräusch (hs_dcn): Feuerraten bei lauten Tönen  [verbunden, wirkt, Takt ton, physikalisch, 64 Kanäle, Felder niedrig]
# ===== ENDE VERBINDUNGEN =====
"""Hörnerv, genauere Fassung (Stufe 2 des vollständigen Nachbaus): Rechenschritt nach Vorbild der Hörnervfasern.

Vorbild: Jede innere Haarzelle wird von 10 bis 30 Fasern abgehört. Es gibt drei Sorten (Liberman 1978, Sachs und
Abbas 1974):
- hohe Grundaktivität (~60 Spitzen/s in Stille): sehr empfindlich (Schwelle ~0 dB SPL), schon bei ~20 dB darüber voll
- mittlere (~15/s): Schwelle ~15 dB, Bereich ~35 dB
- niedrige (~0,5/s): Schwelle ~30 dB, Bereich ~60 dB, bleibt auch bei lauter Sprache und im Lärm unterscheidungsfähig
Gewöhnung: Beim Einsatz feuern die Fasern 2- bis 3-mal so stark wie danach; das klingt in ~5 ms (schnell) und
~40 ms (kurzfristig) ab (Westerman und Smith 1984). Taktbindung: Bis ~1 kHz feuern die Fasern im Takt der Schwingung,
darüber nur noch der Hülle nach (kommt hier aus dem Tiefpass der inneren Haarzelle).

Gerechnet: Feuerrate je Ort und Fasersorte (Spitzen je Sekunde) aus dem Haarzellensignal. Die mittlere Rate (über
~2,5 ms) sättigt und gewöhnt sich, der Takt der Schwingung wird darübergelegt. Die Schwellen werden auf die
Verstärkung der äußeren Haarzellen umgerechnet, damit sie in dB SPL am Ohr stimmen. Gewöhnung als Teilen durch die
eigene, geglättete jüngste Aktivität. Stück für Stück gleich wie am Stück.
Offen: einzelne Spitzen (Zufallsfeuern) werden nicht gezogen, nur die Rate; reicht für alle Stufen darüber.
"""
import numpy as np

from ..signal import RATE, verkleinern
from .innenohr import FaltStrom, Innenohr, _pegel_amplitude, _tiefpass

# Sorte: (Grundaktivität /s, Schwelle dB SPL, Bereich dB)
SORTEN = {"hoch": (60.0, 0.0, 20.0), "mittel": (15.0, 15.0, 35.0), "niedrig": (0.5, 30.0, 60.0)}
HOECHSTRATE = 250.0
GEWOEHNUNG = ((0.005, 1.0), (0.04, 0.8))          # (Zeitkonstante s, Stärke): Einsatz ~2,8-mal so stark wie Dauer
TAKT_MITTEL_S = 0.0025                              # über ~2,5 ms gemittelt bestimmt die Sättigung die mittlere Rate


class Hoerfasern:
    def __init__(self, innenohr=None, rate=RATE, sorten=None):
        self.rate = rate
        io = innenohr or Innenohr(rate=rate)
        self.sorten = sorten or SORTEN
        # Haarzellensignal bei Schwelle und am Ende des Bereichs je Ort (über den Verstärker gerechnet)
        def haarzelle(spl):
            a = _pegel_amplitude(spl) * np.ones((len(io.mitten), 1), np.float32)
            return 0.5 * io.aeussere_haarzellen(a)[:, 0]          # mittlerer Wert der gleichgerichteten Spitze
        self.mitte, self.breite = {}, {}
        for s, (_, schwelle, bereich) in self.sorten.items():
            lo = 20 * np.log10(haarzelle(schwelle))
            hi = 20 * np.log10(haarzelle(schwelle + bereich))
            # 10 % bei der Schwelle, 90 % am Ende des Bereichs: logistische Kurve über dB des Haarzellensignals
            self.mitte[s] = ((lo + hi) / 2)[:, None].astype(np.float32)
            self.breite[s] = ((hi - lo) / (2 * np.log(9)))[:, None].astype(np.float32)
        self.neu()

    def neu(self):
        self._mittel = FaltStrom(_tiefpass(TAKT_MITTEL_S, self.rate)[None])
        self._lp = {s: [FaltStrom(_tiefpass(t, self.rate)[None]) for t, _ in GEWOEHNUNG] for s in self.sorten}

    def __call__(self, haarzellen):
        """Haarzellensignal (kanaele, proben) -> {Sorte: Feuerrate in Spitzen/s (kanaele, proben)}."""
        # Sättigung und Gewöhnung wirken auf die mittlere Rate; das Feuern im Takt der Schwingung bleibt erhalten
        # (auch gesättigte Fasern feuern noch phasengebunden): Takt = Haarzellensignal geteilt durch sein Mittel.
        mittel = self._mittel(haarzellen)
        takt = haarzellen / np.maximum(mittel, 1e-12)
        db = 20 * np.log10(np.maximum(mittel, 1e-12))
        aus = {}
        for s, (grund, _, _) in self.sorten.items():
            antrieb = 1 / (1 + np.exp(-(db - self.mitte[s]) / self.breite[s]))          # 0..1
            nenner = 1.0
            summe = 1.0
            for (t, g), lp in zip(GEWOEHNUNG, self._lp[s]):
                nenner = nenner + g * lp(antrieb)
                summe += g
            mittlere = grund + (HOECHSTRATE - grund) * antrieb * summe / nenner
            # nur der vom Ton angetriebene Teil feuert im Takt, die Grundaktivität bleibt zufällig verteilt
            aus[s] = (grund + (mittlere - grund) * np.clip(takt, 0, np.pi)).astype(np.float32)
        return aus

    @staticmethod
    def huellen(raten, rate=RATE, ziel_rate=1000):
        return {s: verkleinern(r, rate // ziel_rate) for s, r in raten.items()}
