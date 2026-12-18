# ===== VERBINDUNGEN (automatisch aus netz.txt, nicht von Hand ändern) =====
# Modul: Takt, Grundton, Knall (colli), Stand im Hörweg: gebaut, Rechenschritt Huegel
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (8 Modulen):
#   <- Schnecke (schnecke): Frequenzbänder, Hüllkurven  [Umweg der alten Anima, nicht verdrahtet]
#   <- Hörnerv (nerv): Feuerraten  [im Hörweg noch nicht angelegt]
#   <- Einsätze und Lücken (kern): Einsätze, Lautstärke  [verbunden, wirkt, Takt schnell, aktivitaet, physikalisch, 129 Kanäle, Felder stern, lautheit, busch]
#   <- Klangfarbe und Eigengeräusch (hs_dcn): Klangfarbe, Spektralkerben  [verbunden, wirkt, Takt schnell, aktivitaet, 64 Kanäle, Felder spindel]
#   <- Richtung (olive): Richtung  [verbunden, wirkt, Takt ton, physikalisch, 2 Kanäle, Felder richtung]
#   <- Seitliche Schleife (hs_lemniscus): Einsätze, Echohemmung  [verbunden, wirkt, Takt schnell, erregend, hemmend, 128 Kanäle, Felder einsatz, hemmung]
#   <- Silben und Tempo (links): Rückbahn: Hören von oben einstellen  [verbunden, wirkt, Takt mittel, stellend, 64 Kanäle, Felder rinde_verstaerkung]
#   <- Tonhöhe und Erregung (rechtsr): Rückbahn: Hören von oben einstellen  [verbunden, wirkt, Takt mittel, stellend, 64 Kanäle, Felder rinde_verstaerkung]
#
# SCHICKT AN (9 Module):
#   -> Tor und Gewöhnung (thal): Takt, Grundton, Knall  [verbunden, wirkt, Takt schnell, aktivitaet, erregend, physikalisch, 516 Kanäle, Felder profil, einsatz, lautheit, modulation, tonhoehe, seite]
#   -> Notfall-Nebenweg (neben): Knall, Lautstärke  [verbunden, wirkt, Takt schnell, aktivitaet, erregend, 65 Kanäle, Felder einsatz, lautheit]
#   -> Tonhöhe und Erregung (rechtsr): Grundton  [Umweg der alten Anima, nicht verdrahtet]
#   -> Ohr-Rückregler (hs_olivoc): Rückbahn von oben  [Steckplatz (Ruhewert 1), Takt langsam, stellend, 1 Kanäle, Felder aufmerksamkeit]
#   -> Schneller Sehweg (huegel): woher der Ton kommt  [im Hörweg noch nicht angelegt]
#   -> Brückenkerne (hs_bruecke): Takt, Grundton  [im Hörweg noch nicht angelegt]
#   -> Weck-Netz (hs_retik): lauter Ton weckt  [im Hörweg noch nicht angelegt]
#   -> Wach- und Weichenkern (hs_ppt): lauter Ton, Vorwarnung  [im Hörweg noch nicht angelegt]
#   -> Hör-Tor für den Gürtel (zh_mgd): Klangmuster aus der Hügelrinde  [verbunden, wirkt, Takt schnell, aktivitaet, 64 Kanäle, Felder profil]
# ===== ENDE VERBINDUNGEN =====
"""Unterer Hügel (Colliculus inferior), Stufe 5 des vollständigen Nachbaus: Rechenschritte nach Vorbild der großen
Sammelstelle im Mittelhirn. Fast alle Bahnen von unten laufen hier zusammen, bevor es zum Thalamus geht.

Vorbild und was gerechnet wird:
- Klangprofil von den Sternzellen, gehemmt kurz nach jedem Einsatz (Hemmung aus der Schleifenbahn): Echos werden
  schwächer weitergegeben.
- Schwankungstempo der Hülle je Ort (Zellen sind auf bestimmte Tempi abgestimmt: 2-8 Hz Silben und Wörter, 16-64 Hz
  Rauheit und Stimmklang). Gerechnet: Bandpässe um 2, 4, 8, 16, 32, 64 Hz auf dem Klangprofil, gleichgerichtet.
- Tonhöhe aus dem Zeitmuster (Selbstähnlichkeit des Buschzellen-Takts über alle Orte, Summen-Autokorrelation nach
  Meddis und O'Mard): Grundton 70-600 Hz und wie klar er ist, alle 10 ms über 40 ms. Erkennt auch einen fehlenden
  Grundton aus seinen Obertönen, wie der Mensch.
- Richtung aus Olive (Zeit- und Pegelunterschied) zu einer Seite -1 (links) .. 1 (rechts) zusammengefasst.
- Rückmeldung aus der Hörrinde: Verstärkung je Ort (Steckplatz, bis dahin 1).
- Spindelzellen (Kerben im Spektrum, später oben/unten) werden durchgereicht.
"""
import numpy as np

from ..ohr.innenohr import FaltStrom, _tiefpass
from ..signal import RATE

BAENDER_HZ = (2, 4, 8, 16, 32, 64)


def _bandpass(fc, takt, q=1.0):
    """Modulationsfilter um fc (Güte ~1, wie gemessen im Hügel): Gammaton 2. Ordnung, Verstärkung 1 bei fc."""
    b = fc / q
    t = np.arange(int(4.0 / b * takt) + 1) / takt
    h = t * np.exp(-2 * np.pi * b * t) * np.cos(2 * np.pi * fc * t)
    G = np.abs(np.sum(h * np.exp(-2j * np.pi * fc * t)))
    return (h / G).astype(np.float32)


class Huegel:
    def __init__(self, rate=RATE, takt=1000, f0_bereich=(70.0, 600.0), fenster_s=0.04, schritt_s=0.01,
                 hemm_staerke=0.8):
        self.rate = rate
        self.takt = takt
        self.lag_min = int(rate / f0_bereich[1])
        self.lag_max = int(rate / f0_bereich[0])
        self.fenster = int(fenster_s * rate)
        self.schritt = int(schritt_s * rate)
        self.hemm_staerke = hemm_staerke
        self.neu()

    def neu(self):
        self._baender = [FaltStrom(_bandpass(fc, self.takt)[None]) for fc in BAENDER_HZ]
        self._puffer = None              # Buschzellen-Takt der letzten 40 ms
        self._n = 0

    def _tonhoehe(self, busch):
        C, n = busch.shape
        p = np.concatenate([np.zeros((C, self.fenster), np.float32) if self._puffer is None else self._puffer, busch], 1)
        start = self._n                  # Probe-Index (gesamt) von busch[:, 0]; p[:, fenster] entspricht ihm
        f0, klar = [], []
        # Rahmen enden an jedem vollen 10-ms-Schritt (gesamt gezählt)
        erstes = -(-(start + 1) // self.schritt) * self.schritt
        for ende in range(erstes, start + n + 1, self.schritt):
            if ende < self.fenster:      # erst ab 40 ms Ton
                continue
            w = p[:, ende - start:ende - start + self.fenster]      # p[:, j] ist Probe start - fenster + j
            w = w - w.mean(1, keepdims=True)
            N = 1 << int(np.ceil(np.log2(2 * self.fenster)))
            F = np.fft.rfft(w, N)
            ak = np.fft.irfft((F * np.conj(F)).real, N)[:, :self.lag_max + 1].sum(0)
            if ak[0] <= 0:
                f0.append(np.nan)
                klar.append(0.0)
                continue
            ak = ak / ak[0] * self.fenster / (self.fenster - np.arange(ak.size))     # kürzere Überlappung ausgleichen
            bereich = ak[self.lag_min:self.lag_max + 1]
            spitze = bereich.max()
            lag = self.lag_min + int(np.argmax(bereich >= 0.9 * spitze))              # kleinster fast gleich hoher
            f0.append(self.rate / lag if spitze > 0.3 else np.nan)
            klar.append(float(np.clip(spitze, 0, 1)))
        self._puffer = p[:, -self.fenster:]
        return np.array(f0, np.float32), np.array(klar, np.float32)

    def __call__(self, stern, busch, einsatz=None, hemmung=None, richtung=None, rinde_verstaerkung=None, lautheit=None,
                 spindel=None):
        """stern (orte, ms), busch (orte, proben), einsatz/hemmung aus der Schleifenbahn (orte, ms),
        richtung aus der Olive (Wörterbuch oder None), rinde_verstaerkung (orte,) Rückmeldung von oben.
        -> {"profil": (orte, ms) 0..1, "modulation": (orte, bänder, ms), "f0_hz"/"klarheit": je 10 ms,
            "einsatz": (orte, ms), "seite": -1..1 je Probe oder None, "lautheit": (ms,) durchgereicht}"""
        profil = stern
        if hemmung is not None:
            profil = profil * np.clip(1 - self.hemm_staerke * hemmung, 0, 1)
        if rinde_verstaerkung is not None:
            profil = profil * np.asarray(rinde_verstaerkung, np.float32)[:, None]
        profil = np.clip(profil, 0, 1).astype(np.float32)
        modulation = np.stack([np.abs(b(profil)) for b in self._baender], 1).astype(np.float32)
        f0, klar = self._tonhoehe(busch)
        self._n += busch.shape[1]
        seite = None
        if richtung is not None and richtung.get("itd_s") is not None:
            seite = np.clip(-0.5 * richtung["itd_s"] / 0.0007 - 0.5 * richtung["ild"], -1, 1)   # links = -1.astype(np.float32)
        return {"profil": profil, "modulation": modulation, "f0_hz": f0, "klarheit": klar,
                "einsatz": einsatz, "seite": seite, "lautheit": lautheit, "spindel": spindel}
