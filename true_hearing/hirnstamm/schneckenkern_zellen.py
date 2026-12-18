# ===== VERBINDUNGEN (automatisch aus netz.txt, nicht von Hand ändern) =====
# Modul: Einsätze und Lücken (kern), Stand im Hörweg: gebaut, Rechenschritt Schneckenkernzellen
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (5 Modulen):
#   <- Schnecke (schnecke): Frequenzbänder, am Hörnerv vorbei  [Umweg der alten Anima, nicht verdrahtet]
#   <- Hörnerv (nerv): Feuerraten  [verbunden, wirkt, Takt ton, physikalisch, 64 Kanäle, Felder hoch]
#   <- Fasern für Lautes (si_leise): Feuerraten bei lauten Tönen und Lärm  [verbunden, wirkt, Takt ton, physikalisch, 64 Kanäle, Felder niedrig]
#   <- Ohr-Rückregler (hs_olivoc): Abzweig: Schneckenkern mit einstellen  [im Hörweg noch nicht angelegt]
#   <- Hörnervfasern mittlerer Grundaktivität (si_nerv_mittel): Fasern mittlerer Grundaktivität  [verbunden, wirkt, fehlt noch in netz.txt, Takt ton, physikalisch, 64 Kanäle, Felder mittel]
#
# SCHICKT AN (9 Module):
#   -> Takt, Grundton, Knall (colli): Einsätze, Lautstärke  [verbunden, wirkt, Takt schnell, aktivitaet, physikalisch, 129 Kanäle, Felder stern, lautheit, busch]
#   -> Richtung (olive): beide Ohren vergleichen, über den Trapezkörper auch zur Gegenseite  [verbunden, wirkt, Takt ton, physikalisch, 64 Kanäle, Felder busch]
#   -> Tor und Gewöhnung (thal): Einsätze (Nebenweg)  [im Hörweg noch nicht angelegt]
#   -> Silben und Tempo (links): Silbeneinsätze  [Umweg der alten Anima, nicht verdrahtet]
#   -> Seitliche Schleife (hs_lemniscus): Einsätze, genaues Timing  [verbunden, wirkt, Takt schnell, aktivitaet, 64 Kanäle, Felder oktopus]
#   -> Ohr-Rückregler (hs_olivoc): Lautstärke im Lärm  [im Hörweg noch nicht angelegt]
#   -> Schreckreflex (hs_schreck): plötzlicher lauter Einsatz  [im Hörweg noch nicht angelegt, Verzögerung laut Karte unter 10 ms]
#   -> Notfall-Nebenweg (neben): Einsätze, kurzer Weg  [im Hörweg noch nicht angelegt]
#   -> Gesichtskern (hs_facialis): lauter Ton: Steigbügelreflex  [im Hörweg noch nicht angelegt, Verzögerung laut Karte um 10 ms]
#
# ------------------------------------------------------------
# Modul: Klangfarbe und Eigengeräusch (hs_dcn), Stand im Hörweg: gebaut, Rechenschritt Schneckenkernzellen
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (4 Modulen):
#   <- Hörnerv (nerv): Feuerraten  [verbunden, wirkt, Takt ton, physikalisch, 64 Kanäle, Felder hoch]
#   <- Fasern für Lautes (si_leise): Feuerraten bei lauten Tönen  [verbunden, wirkt, Takt ton, physikalisch, 64 Kanäle, Felder niedrig]
#   <- Lärmschmerz-Fasern (si_typ2): zu laut, Schaden  [im Hörweg noch nicht angelegt]
#   <- Mund- und Gesichtsgefühl (hs_trigsens): eigene Mundbewegung  [Steckplatz (Ruhewert 0), Takt mittel, hemmend, 64 Kanäle, Felder eigenbewegung]
#
# SCHICKT AN (1 Module):
#   -> Takt, Grundton, Knall (colli): Klangfarbe, Spektralkerben  [verbunden, wirkt, Takt schnell, aktivitaet, 64 Kanäle, Felder spindel]
# ===== ENDE VERBINDUNGEN =====
"""Schneckenkern mit seinen Zellarten (Stufe 3 des vollständigen Nachbaus): Rechenschritte nach Vorbild der ersten
Umschaltstation im Hirnstamm. Hier teilt sich der Hörweg in parallele Bahnen, jede Zellart zieht etwas anderes heraus.

Vorbild und was gerechnet wird:
- Buschzellen (vorderer Kern): bekommen wenige, sehr große Synapsen von Hörnervfasern und feuern nur, wenn mehrere
  gleichzeitig ankommen. So wird der Takt der Schwingung noch genauer als im Nerv. -> an die Olive (Richtung).
  Gerechnet: Gleichzeitigkeit als Quadrat des Taktanteils, wieder auf die mittlere Rate gebracht.
- Sternzellen, T-Typ ("Chopper"): melden die Lautstärke je Tonhöhe so, dass das Klangprofil (z. B. Vokal-Formanten)
  von leise bis laut und im Lärm erhalten bleibt. Sie hören vor allem auf die Fasersorte, die gerade nicht gesättigt
  ist. -> an den unteren Hügel (Was wird gesagt). Gerechnet: je Ort die Fasersorten nach ihrem Arbeitsbereich gewichtet,
  1-ms-Takt, minus breite Hemmung durch D-Sternzellen.
- Sternzellen, D-Typ: sammeln über eine breite Spanne von Tonhöhen und hemmen die T-Sternzellen breitbandig. So hebt
  sich ein Klangprofil von breitem Rauschen ab.
- Oktopuszellen: sammeln viele Fasern über eine breite Spanne und melden auf unter 1 ms genau, wann ein Laut beginnt
  (Plosive wie p, t, k, Klicks). -> an die seitliche Schleifenbahn. Gerechnet: Anstieg der Rate über ±6 Orte,
  gemeinsam über einer Schwelle.
- Spindelzellen (hinterer Kern): reagieren auf Kerben im Spektrum (Ohrmuschel-Hinweise für oben/unten) und auf
  Kanten; dort kommt auch das Signal der eigenen Kopf- und Kieferbewegung an, damit eigene Geräusche (Kauen, eigene
  Stimme) gedämpft werden. -> an den unteren Hügel. Gerechnet: breite Erregung minus schmale Hemmung am eigenen Ort;
  Eigenbewegung als Steckplatz.
"""
import numpy as np

from ..ohr.hoernerv_fasern import HOECHSTRATE, SORTEN
from ..ohr.innenohr import FaltStrom, _tiefpass
from ..signal import RATE


class Blockmittel:
    """Mittelt Stück für Stück über feste Blöcke (z. B. 16 Proben = 1 ms) und merkt sich den angefangenen Block."""

    def __init__(self, laenge):
        self.laenge = laenge
        self.rest = None

    def __call__(self, x):
        if self.rest is not None:
            x = np.concatenate([self.rest, x], -1)
        voll = x.shape[-1] // self.laenge
        self.rest = x[..., voll * self.laenge:]
        return x[..., :voll * self.laenge].reshape(*x.shape[:-1], voll, self.laenge).mean(-1)


def _ueber_orte(x, breite):
    """Mittel über ±breite benachbarte Orte (Rand: nur vorhandene)."""
    if x.shape[1] == 0:
        return x
    k = np.ones(2 * breite + 1)
    summe = np.apply_along_axis(lambda v: np.convolve(v, k, "same"), 0, x)
    anzahl = np.convolve(np.ones(x.shape[0]), k, "same")[:, None]
    return summe / anzahl


class Schneckenkernzellen:
    def __init__(self, rate=RATE, takt=1000, oktopus_breite=6, d_breite=16, d_hemmung=0.2, oktopus_schwelle=0.3):
        self.rate = rate
        self.takt = takt
        self.oktopus_breite = oktopus_breite
        self.d_breite = d_breite
        self.d_hemmung = d_hemmung
        self.oktopus_schwelle = oktopus_schwelle
        self.neu()

    def neu(self):
        tp = _tiefpass(0.0025, self.rate)[None]
        self._m1, self._m2 = FaltStrom(tp), FaltStrom(tp)
        self._block = Blockmittel(self.rate // self.takt)
        self._letzte_hoch = None

    def __call__(self, fasern, eigenbewegung=None):
        """fasern: {Sorte: Rate (kanaele, proben)} vom Hörnerv. eigenbewegung: erwartetes eigenes Geräusch je Ort
        (kanaele,) 0..1 (Steckplatz, bis dahin keins). -> Wörterbuch der Zellarten:
        busch (kanaele, proben, Spitzen/s, 16 kHz), stern / d_stern / oktopus / spindel (kanaele, ms, 0..1, 1 kHz),
        lautheit (ms,) 0..1 über alle Orte."""
        # Buschzellen: Gleichzeitigkeit mehrerer Fasern schärft den Takt
        x = (fasern["hoch"] + fasern["mittel"] + fasern["niedrig"]) / 3      # Endkolben von allen Fasersorten
        m = np.maximum(self._m1(x), 1e-6)
        t2 = (x / m) ** 2
        busch = (m * t2 / np.maximum(self._m2(t2), 1e-6)).astype(np.float32)

        # 1-ms-Takt, Raten 0..1 je Sorte (über der Grundaktivität)
        alle = np.stack([fasern[s] for s in SORTEN])
        blk = self._block(alle)
        u = {s: np.clip((blk[i] - g) / (HOECHSTRATE - g), 0, 3) for i, (s, (g, _, _)) in enumerate(SORTEN.items())}

        # T-Sternzellen: Gewicht je Sorte nach Arbeitsbereich (ungesättigt zählt), unempfindliche Sorte bevorzugt
        gew = {s: (np.clip(u[s], 0, 1) * (1 - np.clip(u[s], 0, 1)) * 4 + 0.05) * w
               for s, w in zip(SORTEN, (0.5, 1.0, 2.0))}
        profil = sum(gew[s] * np.clip(u[s], 0, 1) for s in SORTEN) / sum(gew.values())
        d_stern = _ueber_orte(profil, self.d_breite)                       # breit sammelnde D-Sternzellen
        stern = np.clip((profil - self.d_hemmung * d_stern) / (1 - self.d_hemmung), 0, 1)

        # Oktopuszellen: gemeinsamer Anstieg über viele Orte
        hoch = np.clip(u["hoch"], 0, 3)
        vorher = hoch[:, :1] if self._letzte_hoch is None else self._letzte_hoch
        anstieg = np.maximum(np.diff(np.concatenate([vorher, hoch], 1), axis=1), 0)
        if hoch.shape[1]:
            self._letzte_hoch = hoch[:, -1:]
        oktopus = np.clip(_ueber_orte(anstieg, self.oktopus_breite) - self.oktopus_schwelle, 0, None)
        oktopus = np.clip(oktopus / (1 - self.oktopus_schwelle), 0, 1)

        # Spindelzellen: breite Erregung minus schmale Hemmung am eigenen Ort, eigene Geräusche abgezogen
        mitte = np.clip(u["mittel"], 0, 1)
        spindel = np.clip(_ueber_orte(mitte, 4) - mitte, 0, 1)
        if eigenbewegung is not None:
            spindel = np.clip(spindel - np.asarray(eigenbewegung)[:, None], 0, 1)

        f32 = lambda a: np.asarray(a, np.float32)
        # Lautheit über alle Orte (Sternzellen feuern auch mit dem Pegel schneller; am weitesten reicht die
        # unempfindliche Fasersorte)
        lautheit = np.clip(u["niedrig"], 0, 1).mean(0)
        return {"busch": busch, "stern": f32(stern), "d_stern": f32(d_stern), "oktopus": f32(oktopus),
                "spindel": f32(spindel), "lautheit": f32(lautheit)}
