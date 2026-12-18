# ===== VERBINDUNGEN (automatisch aus netz.txt, nicht von Hand ändern) =====
# Modul: Richtung (olive), Stand im Hörweg: gebaut, Rechenschritt Olive
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (1 Modulen):
#   <- Einsätze und Lücken (kern): beide Ohren vergleichen, über den Trapezkörper auch zur Gegenseite  [verbunden, wirkt, Takt ton, physikalisch, 64 Kanäle, Felder busch]
#
# SCHICKT AN (2 Module):
#   -> Takt, Grundton, Knall (colli): Richtung  [verbunden, wirkt, Takt ton, physikalisch, 2 Kanäle, Felder richtung]
#   -> Seitliche Schleife (hs_lemniscus): Richtung, Pegelvergleich  [im Hörweg noch nicht angelegt]
#
# ------------------------------------------------------------
# Modul: Ohr-Rückregler (hs_olivoc), Stand im Hörweg: gebaut, Rechenschritt Olive
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (2 Modulen):
#   <- Einsätze und Lücken (kern): Lautstärke im Lärm  [im Hörweg noch nicht angelegt]
#   <- Takt, Grundton, Knall (colli): Rückbahn von oben  [Steckplatz (Ruhewert 1), Takt langsam, stellend, 1 Kanäle, Felder aufmerksamkeit]
#
# SCHICKT AN (4 Module):
#   -> Verstärker-Haarzellen (si_aeussere_hz): Verstärkung herunter (mediale Rückbahn)  [verbunden, wirkt, Verzögerung 25 ms (im Rechenschritt Innenohr), Takt schnell, stellend, 1 Kanäle, Felder moc]
#   -> Einsätze und Lücken (kern): Abzweig: Schneckenkern mit einstellen  [im Hörweg noch nicht angelegt]
#   -> Hörnerv (nerv): Hörnervenfasern unter den inneren Haarzellen einstellen (laterale Rückbahn)  [im Hörweg noch nicht angelegt]
#   -> Fasern für Lautes (si_leise): Fasern für Lautes einstellen (laterale Rückbahn)  [im Hörweg noch nicht angelegt]
#
# ------------------------------------------------------------
# Modul: Gesichtskern (hs_facialis), Stand im Hörweg: gebaut, Rechenschritt Olive
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (10 Modulen):
#   <- Einsätze und Lücken (kern): lauter Ton: Steigbügelreflex  [im Hörweg noch nicht angelegt, Verzögerung laut Karte um 10 ms]
#   <- Gefühlslaute (hoehle): Lachen  [im Hörweg noch nicht angelegt]
#   <- Lautmuster (hs_vokal): Lippen, Mundform  [im Hörweg noch nicht angelegt]
#   <- Mund- und Gesichtsgefühl (hs_trigsens): Lidschlag bei Berührung  [im Hörweg noch nicht angelegt]
#   <- Schluckmuster (hs_schluck): Lippen schließen  [im Hörweg noch nicht angelegt]
#   <- Schreckreflex (hs_schreck): Blinzeln  [im Hörweg noch nicht angelegt]
#   <- Schlafstarre (hs_atonie): stumm  [im Hörweg noch nicht angelegt]
#   <- Gelernter Lidschlag (hs_rot_gross): gelernter Lidschlag, Zeitpunkt (gekreuzt)  [im Hörweg noch nicht angelegt]
#   <- Sprech- und Gesichtsmotorik (motorik): Lippen  [im Hörweg noch nicht angelegt]
#   <- Gewollte Mimik (st_mimik): gewollte Mimik  [im Hörweg noch nicht angelegt]
#
# SCHICKT AN (8 Module):
#   -> Mittelohr-Dämpfer (si_ohrmuskeln): Steigbügelmuskel spannen  [verbunden, wirkt, Verzögerung 60 ms (im Rechenschritt Mittelohr), Takt schnell, stellend, 1 Kanäle, Felder reflex]
#   -> Lider und Blinzeln (si_lider): Blinzeln, Lid schließen  [im Hörweg noch nicht angelegt]
#   -> Lächeln (si_lachmuskel): Lächeln  [im Hörweg noch nicht angelegt]
#   -> Lachfältchen (si_augenring): Lachfältchen  [im Hörweg noch nicht angelegt]
#   -> Stirn und Brauen (si_stirnmuskel): Brauen  [im Hörweg noch nicht angelegt]
#   -> Mundwinkel und Nase (si_mundwinkel): Mundwinkel, Nase  [im Hörweg noch nicht angelegt]
#   -> Lippen (si_lippen): Lippen formen  [im Hörweg noch nicht angelegt]
#   -> Rachen (si_rachen): Zungenbein hinten heben  [im Hörweg noch nicht angelegt]
#
# ------------------------------------------------------------
# Modul: Seitliche Schleife (hs_lemniscus), Stand im Hörweg: gebaut, Rechenschritt Schleifenbahn
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (2 Modulen):
#   <- Einsätze und Lücken (kern): Einsätze, genaues Timing  [verbunden, wirkt, Takt schnell, aktivitaet, 64 Kanäle, Felder oktopus]
#   <- Richtung (olive): Richtung, Pegelvergleich  [im Hörweg noch nicht angelegt]
#
# SCHICKT AN (1 Module):
#   -> Takt, Grundton, Knall (colli): Einsätze, Echohemmung  [verbunden, wirkt, Takt schnell, erregend, hemmend, 128 Kanäle, Felder einsatz, hemmung]
# ===== ENDE VERBINDUNGEN =====
"""Obere Olive und seitliche Schleifenbahn (Stufe 4 des vollständigen Nachbaus).

Obere Olive, Vorbild und Rechnung:
- Mediale Olive: Zellen vergleichen den Takt der Buschzellen beider Ohren. Jede Zelle hat eine andere eingebaute
  Verzögerung (Jeffress-Modell) und feuert, wenn beide Seiten gleichzeitig ankommen. So wird ein Zeitunterschied
  von bis zu ~0,7 ms gemessen, vor allem bei tiefen Tönen. Gerechnet: Produkt links mal verzögert rechts je
  Verzögerung -0,7..+0,7 ms, geglättet über ~20 ms, für Orte unter 1,5 kHz.
- Laterale Olive: vergleicht die Lautstärke beider Ohren (Kopfschatten bei hohen Tönen): Erregung vom eigenen Ohr,
  Hemmung vom anderen. Gerechnet: Kontrast der Buschzellen-Raten links gegen rechts über ~20 ms, Orte über 1,5 kHz.
- Ursprung der Rückmeldefasern an die äußeren Haarzellen (medial-olivocochleär): Stärke 0..2 aus Aufmerksamkeit von
  oben. Die eigentliche Pegelschleife wird im Innenohr mitgerechnet (gleicher Kreis, kürzester Weg).
Mit einem Mikrofon gibt es keine Richtung: dann ehrlich leer (None).

Seitliche Schleifenbahn (Nucleus lemnisci lateralis), Vorbild und Rechnung:
- Ventraler Kern: übernimmt die genauen Einsätze der Oktopuszellen und hemmt den unteren Hügel kurz nach jedem
  Einsatz. So zählt der erste Schall, ein Echo 2 bis 20 ms später wird unterdrückt (Präzedenzeffekt: wir hören einen
  Sprecher im Raum, nicht seine Wandechos). Gerechnet: Hemmung springt mit jedem Einsatz hoch und klingt mit ~10 ms ab.
"""
import numpy as np

from ..ohr.innenohr import FaltStrom, _tiefpass
from ..signal import RATE


class Olive:
    def __init__(self, mitten, rate=RATE, max_itd_s=0.0007, glatt_s=0.02, grenze_hz=1500.0):
        self.rate = rate
        self.mitten = np.asarray(mitten)
        self.lags = np.arange(-int(max_itd_s * rate), int(max_itd_s * rate) + 1)
        self.tief = self.mitten < grenze_hz
        self.glatt_s = glatt_s
        self.neu()

    def neu(self):
        tp = _tiefpass(self.glatt_s, self.rate)[None, None]
        self._glatt, self._pegel_l, self._pegel_r = FaltStrom(tp), FaltStrom(tp), FaltStrom(tp)
        self._r_vorher = None
        self._l_vorher = None

    def moc_staerke(self, aufmerksamkeit=1.0):
        """Stärke der Rückmeldung an die äußeren Haarzellen (Leitung olive.moc_staerke)."""
        return float(np.clip(aufmerksamkeit, 0, 2))

    def reflex_staerke(self, aufmerksamkeit=1.0):
        """Steuerung des Steigbügelreflexes (Leitung hirnstamm.reflex_staerke); bleibt bei Aufmerksamkeit gleich."""
        return 1.0

    def __call__(self, busch_links, busch_rechts=None):
        """Buschzellen links und rechts (orte, proben) ->
        {"itd_karte": (verzögerungen, proben) Gleichzeitigkeit je Verzögerung (tiefe Orte gesammelt) oder None,
         "itd_s": geschätzter Zeitunterschied je Probe (rechts später = positiv) oder None,
         "ild": Pegelvergleich je Probe -1..1 (links lauter = positiv, hohe Orte) oder None}"""
        if busch_rechts is None:
            return {"itd_karte": None, "itd_s": None, "ild": None}
        L = busch_links[self.tief]
        R = busch_rechts[self.tief]
        n = L.shape[1]
        m = len(self.lags) // 2
        Rh = np.concatenate([np.zeros((R.shape[0], m), R.dtype) if self._r_vorher is None else self._r_vorher, R], 1)
        Lh = np.concatenate([np.zeros((L.shape[0], m), L.dtype) if self._l_vorher is None else self._l_vorher, L], 1)
        self._r_vorher = Rh[:, -m:]
        self._l_vorher = Lh[:, -m:]
        karte = np.empty((len(self.lags), n), np.float32)
        for i, d in enumerate(self.lags):
            if d >= 0:                                       # rechts kommt d Proben später an: L(t-d) * R(t)
                p = Lh[:, m - d:m - d + n] * Rh[:, m:m + n]
            else:                                            # links kommt später an: L(t) * R(t-|d|)
                p = Lh[:, m:m + n] * Rh[:, m + d:m + d + n]
            karte[i] = p.mean(0)
        karte = self._glatt(karte[None])[0]
        itd = self.lags[np.argmax(karte, 0)] / self.rate
        # Laterale Olive: Erregung vom eigenen Ohr, Hemmung vom anderen (über den Trapezkörper)
        hoch = ~self.tief
        rl = self._pegel_l(busch_links[hoch].mean(0)[None, None])[0, 0]
        rr = self._pegel_r(busch_rechts[hoch].mean(0)[None, None])[0, 0]
        ild = np.tanh(3 * np.log(np.maximum(rl, 1e-3) / np.maximum(rr, 1e-3)))   # Kennlinie wie LSO-Zellen: -1..1
        return {"itd_karte": karte, "itd_s": itd.astype(np.float32), "ild": ild.astype(np.float32)}


class Schleifenbahn:
    def __init__(self, takt=1000, hemm_zeit_s=0.01, hemm_staerke=1.5):
        self.takt = takt
        self.a = float(np.exp(-1.0 / (hemm_zeit_s * takt)))
        self.staerke = hemm_staerke
        self.neu()

    def neu(self):
        self._h = None

    def __call__(self, oktopus):
        """oktopus (orte, ms) 0..1 -> {"einsatz": erste Einsätze, Echos gehemmt (orte, ms), "hemmung": an den Hügel}"""
        C, n = oktopus.shape
        h = np.zeros(C, np.float32) if self._h is None else self._h
        aus = np.empty_like(oktopus)
        hem = np.empty_like(oktopus)
        for t in range(n):                       # 1 kHz: Schleife über Millisekunden ist schnell genug
            e = np.clip(oktopus[:, t] - self.staerke * h, 0, 1)
            aus[:, t] = e
            hem[:, t] = h
            h = h * self.a + e
        self._h = h
        return {"einsatz": aus, "hemmung": hem}
