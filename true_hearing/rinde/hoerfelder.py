# ===== VERBINDUNGEN (automatisch aus netz.txt, nicht von Hand ändern) =====
# Modul: Silben und Tempo (links), Stand im Hörweg: gebaut, Rechenschritt Hoerkern
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (12 Modulen):
#   <- Schnecke (schnecke): Hüllkurven für Silben  [Umweg der alten Anima, nicht verdrahtet]
#   <- Einsätze und Lücken (kern): Silbeneinsätze  [Umweg der alten Anima, nicht verdrahtet]
#   <- Tor und Gewöhnung (thal): Hörsignal  [verbunden, wirkt, Takt schnell, aktivitaet, 64 Kanäle, Felder an_rinde]
#   <- Acetylcholin-Kern (ach): schärfen  [im Hörweg noch nicht angelegt]
#   <- Balken (balken): Hörsignal der rechten Hörrinde  [im Hörweg noch nicht angelegt, Verzögerung laut Karte etwa 10 bis 20 ms (Ringo 1994)]
#   <- Vormauer (in_claustrum): Ablenkung dämpfen  [im Hörweg noch nicht angelegt]
#   <- Eigene Stimme erkennen (efferenz): eigene Stimme früh dämpfen  [Steckplatz (Ruhewert 0), Takt mittel, hemmend, 1 Kanäle, Felder eigene_stimme, Verzögerung laut Karte etwa 100 ms]
#   <- Lautmuster links (sl_guertel_l): Rückmeldung  [Steckplatz (Ruhewert 1), Takt mittel, stellend, 64 Kanäle, Felder von_oben]
#   <- Silben- und Satztakt (nz_sprachtakt): Lauttakt im Silbentakt  [im Hörweg noch nicht angelegt]
#   <- Schneller Gleichtakt (nz_gamma): Laute bündeln  [im Hörweg noch nicht angelegt]
#   <- Halte-Takt von oben (nz_beta): Erwartung von oben  [im Hörweg noch nicht angelegt]
#   <- Ausblend-Takt (nz_alpha): ausblenden  [im Hörweg noch nicht angelegt]
#
# SCHICKT AN (10 Module):
#   -> Verteiler (verteiler): Tempo, Silben  [im Hörweg noch nicht angelegt]
#   -> Lautmuster links (sl_guertel_l): Silbeneinsätze, schnelle Lautwechsel  [verbunden, wirkt, Takt mittel, aktivitaet, 64 Kanäle, Felder aktivitaet]
#   -> Takt, Grundton, Knall (colli): Rückbahn: Hören von oben einstellen  [verbunden, wirkt, Takt mittel, stellend, 64 Kanäle, Felder rinde_verstaerkung]
#   -> Tor und Gewöhnung (thal): Rückmeldung aus Schicht 6, Erwartung  [verbunden, wirkt, Takt mittel, stellend, 64 Kanäle, Felder rinde_verstaerkung]
#   -> Thalamus-Torschale (rtn): Tor stellen  [im Hörweg noch nicht angelegt]
#   -> Notfall-Nebenweg (neben): Rückmeldung aus Schicht 6  [im Hörweg noch nicht angelegt]
#   -> Balken (balken): Hörsignal, Silben  [im Hörweg noch nicht angelegt]
#   -> Körper und Sinne verbinden (in_mitte): Gehörtes  [im Hörweg noch nicht angelegt]
#   -> Vormauer (in_claustrum): Hörbild  [im Hörweg noch nicht angelegt]
#   -> Silben- und Satztakt (nz_sprachtakt): Hüllkurve der Sprache  [verbunden, wirkt, Takt mittel, aktivitaet, 1 Kanäle, Felder huelle]
#
# ------------------------------------------------------------
# Modul: Tonhöhe und Erregung (rechtsr), Stand im Hörweg: gebaut, Rechenschritt Hoerkern
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (10 Modulen):
#   <- Schnecke (schnecke): Klangfarbe  [Umweg der alten Anima, nicht verdrahtet]
#   <- Takt, Grundton, Knall (colli): Grundton  [Umweg der alten Anima, nicht verdrahtet]
#   <- Tor und Gewöhnung (thal): Hörsignal  [verbunden, wirkt, Takt schnell, aktivitaet, 66 Kanäle, Felder an_rinde, tonhoehe_lage, tonhoehe_klarheit]
#   <- Acetylcholin-Kern (ach): schärfen  [im Hörweg noch nicht angelegt]
#   <- Balken (balken): Hörsignal der linken Hörrinde  [im Hörweg noch nicht angelegt]
#   <- Eigene Stimme erkennen (efferenz): eigene Stimme früh dämpfen  [Steckplatz (Ruhewert 0), Takt mittel, hemmend, 1 Kanäle, Felder eigene_stimme, Verzögerung laut Karte etwa 100 ms]
#   <- Klangmuster rechts (sl_guertel_r): Rückmeldung  [Steckplatz (Ruhewert 1), Takt mittel, stellend, 64 Kanäle, Felder von_oben]
#   <- Silben- und Satztakt (nz_sprachtakt): Silben- und Melodietakt  [im Hörweg noch nicht angelegt]
#   <- Schneller Gleichtakt (nz_gamma): Klang bündeln  [im Hörweg noch nicht angelegt]
#   <- Ausblend-Takt (nz_alpha): ausblenden  [im Hörweg noch nicht angelegt]
#
# SCHICKT AN (11 Module):
#   -> Wann antworten (wechsel): Grenzton  [Umweg der alten Anima, nicht verdrahtet]
#   -> Verteiler (verteiler): Lautheit, Melodie, Erregung  [im Hörweg noch nicht angelegt]
#   -> Liedgedächtnis (musik): Melodieform  [Umweg der alten Anima, nicht verdrahtet]
#   -> Klangmuster rechts (sl_guertel_r): Klangmuster  [verbunden, wirkt, Takt mittel, aktivitaet, 88 Kanäle, Felder aktivitaet, tonhoehe_karte]
#   -> Takt, Grundton, Knall (colli): Rückbahn: Hören von oben einstellen  [verbunden, wirkt, Takt mittel, stellend, 64 Kanäle, Felder rinde_verstaerkung]
#   -> Tor und Gewöhnung (thal): Rückmeldung aus Schicht 6  [verbunden, wirkt, Takt mittel, stellend, 64 Kanäle, Felder rinde_verstaerkung]
#   -> Balken (balken): Tonfall, Melodie  [im Hörweg noch nicht angelegt]
#   -> Körper und Sinne verbinden (in_mitte): Gehörtes, Lautheit  [im Hörweg noch nicht angelegt]
#   -> Stimme spüren (in_stimmspuer): eigene Tonhöhe gehört  [im Hörweg noch nicht angelegt]
#   -> Eingang des Mandelkerns (li_la): Tonfall, Rindenweg  [im Hörweg noch nicht angelegt]
#   -> Silben- und Satztakt (nz_sprachtakt): Hüllkurve der Silben  [verbunden, wirkt, Takt mittel, aktivitaet, 1 Kanäle, Felder huelle]
#
# ------------------------------------------------------------
# Modul: Lautmuster links (sl_guertel_l), Stand im Hörweg: gebaut, Rechenschritt Guertel
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (5 Modulen):
#   <- Hör-Tor für den Gürtel (zh_mgd): Klangmuster, links  [verbunden, wirkt, Takt schnell, aktivitaet, 64 Kanäle, Felder an_guertel]
#   <- Balken (balken): Klangmuster von rechts  [im Hörweg noch nicht angelegt]
#   <- Silben und Tempo (links): Silbeneinsätze, schnelle Lautwechsel  [verbunden, wirkt, Takt mittel, aktivitaet, 64 Kanäle, Felder aktivitaet]
#   <- Lautfolgen links (sl_parabelt_l): Rückmeldung  [Steckplatz (Ruhewert 1), Takt mittel, stellend, 64 Kanäle, Felder von_oben]
#   <- Aufmerksamkeit lenken (aufm): hinhören  [Steckplatz (Ruhewert 1), Takt langsam, stellend, 1 Kanäle, Felder aufmerksamkeit]
#
# SCHICKT AN (5 Module):
#   -> Lautfolgen links (sl_parabelt_l): Lautmuster  [verbunden, wirkt, Takt mittel, aktivitaet, 512 Kanäle, Felder muster]
#   -> Klangquellen trennen (sl_planum): Lautmuster, hinterer Teil  [im Hörweg noch nicht angelegt]
#   -> Silben und Tempo (links): Rückmeldung  [Steckplatz (Ruhewert 1), Takt mittel, stellend, 64 Kanäle, Felder von_oben]
#   -> Hör-Tor für den Gürtel (zh_mgd): Rückmeldung aus Schicht 6 und Treiber aus Schicht 5  [im Hörweg noch nicht angelegt]
#   -> Balken (balken): Lautmuster  [im Hörweg noch nicht angelegt]
#
# ------------------------------------------------------------
# Modul: Klangmuster rechts (sl_guertel_r), Stand im Hörweg: gebaut, Rechenschritt Guertel
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (4 Modulen):
#   <- Hör-Tor für den Gürtel (zh_mgd): Klangmuster, rechts  [verbunden, wirkt, Takt schnell, aktivitaet, 64 Kanäle, Felder an_guertel]
#   <- Balken (balken): Lautmuster von links  [im Hörweg noch nicht angelegt]
#   <- Tonhöhe und Erregung (rechtsr): Klangmuster  [verbunden, wirkt, Takt mittel, aktivitaet, 88 Kanäle, Felder aktivitaet, tonhoehe_karte]
#   <- Klangfolgen rechts (sl_parabelt_r): Rückmeldung  [Steckplatz (Ruhewert 1), Takt mittel, stellend, 64 Kanäle, Felder von_oben]
#
# SCHICKT AN (6 Module):
#   -> Klangfolgen rechts (sl_parabelt_r): Klangmuster  [verbunden, wirkt, Takt mittel, aktivitaet, 514 Kanäle, Felder muster, melodie]
#   -> Woher kommt der Klang (sl_wohin): Klang, hinterer Teil  [im Hörweg noch nicht angelegt]
#   -> Unerwartetes hören (sl_abweich): Klangmuster zum Vergleich  [im Hörweg noch nicht angelegt]
#   -> Tonhöhe und Erregung (rechtsr): Rückmeldung  [Steckplatz (Ruhewert 1), Takt mittel, stellend, 64 Kanäle, Felder von_oben]
#   -> Hör-Tor für den Gürtel (zh_mgd): Rückmeldung aus Schicht 6 und Treiber aus Schicht 5  [im Hörweg noch nicht angelegt]
#   -> Balken (balken): Klangmuster  [im Hörweg noch nicht angelegt]
#
# ------------------------------------------------------------
# Modul: Lautfolgen links (sl_parabelt_l), Stand im Hörweg: gebaut, Rechenschritt Parabelt
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (5 Modulen):
#   <- Hör-Tor für den Gürtel (zh_mgd): Lautfolgen, Nebenweg  [im Hörweg noch nicht angelegt]
#   <- Balken (balken): Klangfolgen von rechts  [im Hörweg noch nicht angelegt]
#   <- Lautmuster links (sl_guertel_l): Lautmuster  [verbunden, wirkt, Takt mittel, aktivitaet, 512 Kanäle, Felder muster]
#   <- Sprachlaute (sl_laute): erwarteter Laut  [im Hörweg noch nicht angelegt]
#   <- Rückhall zu den Sinnen (nz_rueckhall): bewusste Spur verstärken  [im Hörweg noch nicht angelegt]
#
# SCHICKT AN (13 Module):
#   -> Sprachlaute (sl_laute): Lautfolgen  [verbunden, wirkt, Takt mittel, aktivitaet, 512 Kanäle, Felder folge]
#   -> Wortgruppen bilden (sl_phrase): vorderer Hörweg (was)  [im Hörweg noch nicht angelegt]
#   -> Hör-Sprech-Brücke (spt): hinterer Hörweg (wie sprechen)  [verbunden, wirkt, Takt mittel, aktivitaet, 512 Kanäle, Felder folge]
#   -> Hören und Sehen vereinen (sts): Laute zum Zusammenführen mit den Lippen  [im Hörweg noch nicht angelegt]
#   -> Lautmuster links (sl_guertel_l): Rückmeldung  [Steckplatz (Ruhewert 1), Takt mittel, stellend, 64 Kanäle, Felder von_oben]
#   -> Arbeitsgedächtnis (ag): Gehörtes ins Arbeitsgedächtnis  [im Hörweg noch nicht angelegt]
#   -> Türsteher (tuer): Gehörtes an die Auswahl  [im Hörweg noch nicht angelegt]
#   -> Kenne ich das (li_peri): Klang kenne ich  [im Hörweg noch nicht angelegt]
#   -> Balken (balken): Lautfolgen  [im Hörweg noch nicht angelegt]
#   -> Hör-Tor für den Gürtel (zh_mgd): Rückmeldung aus Schicht 6  [im Hörweg noch nicht angelegt]
#   -> Wörter abrufen und wählen (st_triang): vorderer Hörweg (was) zum unteren Stirnhirn  [im Hörweg noch nicht angelegt]
#   -> Eingang des Mandelkerns (li_la): Klang, Rindenweg  [im Hörweg noch nicht angelegt]
#   -> Begriffsknoten (sl_begriffe): gehörtes Ding zum Begriff  [im Hörweg noch nicht angelegt]
#
# ------------------------------------------------------------
# Modul: Klangfolgen rechts (sl_parabelt_r), Stand im Hörweg: gebaut, Rechenschritt Parabelt
# Läuft: einmal, Mitte (ein Mikrofon)
#
# BEKOMMT VON (5 Modulen):
#   <- Hör-Tor für den Gürtel (zh_mgd): Klangfolgen, Nebenweg  [im Hörweg noch nicht angelegt]
#   <- Balken (balken): Lautfolgen von links  [im Hörweg noch nicht angelegt]
#   <- Klangmuster rechts (sl_guertel_r): Klangmuster  [verbunden, wirkt, Takt mittel, aktivitaet, 514 Kanäle, Felder muster, melodie]
#   <- Geräusche erkennen (sl_geraeusche): Rückmeldung  [im Hörweg noch nicht angelegt]
#   <- Rückhall zu den Sinnen (nz_rueckhall): bewusste Spur verstärken  [im Hörweg noch nicht angelegt]
#
# SCHICKT AN (10 Module):
#   -> Ist das eine Stimme (sl_stimmklang): Klangfarbe der Stimme  [verbunden, wirkt, Takt mittel, aktivitaet, 520 Kanäle, Felder folge]
#   -> Stimmgefühl (gefton): Melodiebögen  [verbunden, wirkt, Takt mittel, aktivitaet, 520 Kanäle, Felder folge]
#   -> Liedgedächtnis (musik): Melodie über längere Zeit  [im Hörweg noch nicht angelegt]
#   -> Hören und Sehen vereinen (sts): Tonfall  [im Hörweg noch nicht angelegt]
#   -> Sprechmelodie planen (melodie): gehörte Melodie zum Angleichen (rechtes Bogenbündel)  [im Hörweg noch nicht angelegt]
#   -> Klangmuster rechts (sl_guertel_r): Rückmeldung  [Steckplatz (Ruhewert 1), Takt mittel, stellend, 64 Kanäle, Felder von_oben]
#   -> Balken (balken): Klangfolgen  [im Hörweg noch nicht angelegt]
#   -> Hör-Tor für den Gürtel (zh_mgd): Rückmeldung aus Schicht 6  [im Hörweg noch nicht angelegt]
#   -> Eingang des Mandelkerns (li_la): Tonfall, Rindenweg  [im Hörweg noch nicht angelegt]
#   -> Geräusche erkennen (sl_geraeusche): Klangfolgen  [im Hörweg noch nicht angelegt]
# ===== ENDE VERBINDUNGEN =====
"""Hörrinde, Stufe 6 des vollständigen Nachbaus: Rechenschritte nach Vorbild von Kern, Gürtel und Parabelt der
Hörrinde, links und rechts. Eingang ist nur, was der Thalamus durchlässt (kein Weg am Thalamus vorbei).

Vorbild und was gerechnet wird (alles im Takt "mittel" = 10 ms, Werte 0..1):
- Kern (A1, R, RT auf der Heschl-Querwindung; ids links / rechtsr): Zellen sind auf Muster in Zeit UND Tonhöhe
  zugleich abgestimmt (spektro-zeitliche Felder; Modell von Chi, Ru und Shamma 2005): wie schnell sich die Lautstärke
  ändert (Rate, Hz), wie fein das Spektrum gemustert ist (Skala, Zyklen je Oktave) und ob das Muster nach oben oder
  unten wandert. Links fein in der Zeit, rechts fein in der Tonhöhe (Zatorre und Belin 2001, Flinker 2019):
  links Raten 4-32 Hz und grobe Skalen, rechts Raten 1-8 Hz und feine Skalen.
  Dazu die Hülle für den Sprachtakt (links 2-40 Hz, rechts der Silbentakt 2-8 Hz; Giraud und Poeppel 2012),
  rechts eine Tonhöhenkarte (Tonhöhenfeld, Bendor und Wang 2005).
  Gewöhnung an Wiederholtes je Ort (Ulanovsky 2003): ein abweichender Ton fällt auf.
  Gedämpft durch die Efferenzkopie beim eigenen Sprechen (Eliades und Wang 2008).
  Rückmeldung nach unten (Schicht 6, Suga 2000 "egozentrische Auswahl"): Orte, die gerade stark gemeldet werden,
  bekommen im Thalamus und Hügel mehr Verstärkung, ihre Nachbarn weniger.
- Gürtel (sl_guertel_l / _r): fügt Orte zu Mustern zusammen, die eine einzelne Kernzelle nicht sieht
  (Rauschecker 1995, Tian und Rauschecker 2004): Bandbreite (spricht erst an, wenn mehrere Orte zugleich
  aktiv sind = Rauschband statt reinem Ton) und Frequenzgleiten nach oben oder unten (Formantübergänge links schnell,
  rechts langsam), rechts zusätzlich die Richtung der Melodie. Bekommt zusätzlich den breiten Thalamus-Weg (zh_mgd).
  Aufmerksamkeit stellt die Verstärkung (Jäncke 1999).
- Parabelt (sl_parabelt_l / _r): fasst die Gürtelmuster über die Länge von Lauten, Silben und Wörtern zusammen.
  Höhere Hörfelder haben längere Zeitfenster (Lerner 2011, Norman-Haignere 2022): gerechnet als vier gleitende
  Gedächtnisse mit 50, 100, 200 und 400 ms. So hängt die Ausgabe von der Reihenfolge ab (AB ist nicht BA).
  Das Zeit-Tonhöhen-Muster des Kerns (spektrotemporal) steht als Ausgang bereit für die Stufen, die später lernen.
  WAS eine Lautfolge bedeutet (welcher Laut, welche Stimme), wird später gelernt; hier entsteht das Fenster dafür.
"""
import numpy as np

from ..hirnstamm.schneckenkern_zellen import Blockmittel, _ueber_orte
from ..ohr.innenohr import FaltStrom
from ..ohr.schnecke import erb_mitten

TAKT = 100.0                       # Werte je Sekunde (10 ms)
TONHOEHE_ZELLEN = 24               # Tonhöhenkarte rechts, 70-600 Hz logarithmisch
F0_BEREICH = (70.0, 600.0)

SEITEN = {
    "links": {"raten": (4.0, 8.0, 16.0, 32.0), "skalen": (0.0, 0.5, 1.0), "huelle_hz": (2.0, 40.0),
              "gleiten_okt_je_10ms": (0.1, 0.25)},
    "rechts": {"raten": (0.0, 2.0, 4.0, 8.0), "skalen": (1.0, 2.0, 4.0), "huelle_hz": (2.0, 8.0),
               "gleiten_okt_je_10ms": (0.02, 0.05)},
}


def _oktaven(n=64):
    return np.log2(erb_mitten(n) / erb_mitten(n)[0])


def _zeitfilter(rate):
    """Komplexes Zeitfeld (Chi 2005): (w t)^2 e^(-3,5 w t) e^(i 2 pi w t), Verstärkung 1 bei der eigenen Rate.
    Rate 0 = anhaltend: gleitendes Mittel über 100 ms (Zellen, die auf ein gleichbleibendes Spektrum antworten)."""
    if rate == 0:
        a = float(np.exp(-1.0 / (0.1 * TAKT)))
        return ((1 - a) * a ** np.arange(int(0.7 * TAKT) + 1)).astype(np.complex64)
    t = np.arange(int(np.ceil(3.0 / rate * TAKT)) + 1) / TAKT
    h = (rate * t) ** 2 * np.exp(-3.5 * rate * t) * np.exp(2j * np.pi * rate * t)
    h = h - h.mean() * np.exp(-3.5 * rate * t) / np.exp(-3.5 * rate * t).mean()      # kein Gleichanteil
    g = np.abs(np.sum(h * np.exp(-2j * np.pi * rate * t)))
    return (h / g).astype(np.complex64)


def _tonfilter(skala, okt):
    """Komplexes Feld über die Orte (Gabor in Oktaven), Verstärkung 1 für ein Rippelmuster der eigenen Skala.
    Skala 0 = nur ein schmaler Ort (Glocke, 0,25 Oktaven): spricht auf Lautstärkeschwankungen bei jedem Spektrum an."""
    d = np.gradient(okt)
    x = okt[None, :] - okt[:, None]
    if skala == 0:
        g = np.exp(-x ** 2 / (2 * 0.25 ** 2)) * d[None, :]
        return (g / g.sum(1, keepdims=True)).astype(np.complex64)
    sigma = 0.5 / skala
    g = np.exp(-x ** 2 / (2 * sigma ** 2))
    S = g * np.exp(2j * np.pi * skala * x) * d[None, :]
    S = S - (S.sum(1, keepdims=True) / (g * d[None, :]).sum(1, keepdims=True)) * g * d[None, :]   # kein Gleichanteil
    probe = np.exp(2j * np.pi * skala * okt)
    staerke = np.abs(S @ probe)                     # je Ort; am Rand kleiner, dort trotzdem auf 1 bringen
    return (S / np.maximum(staerke, 1e-6)[:, None]).astype(np.complex64)


def _bandpass_kausal(tief, hoch):
    """Bandpass aus zwei gleitenden Mitteln (schnell minus langsam), nur Vergangenheit."""
    def glatt(f):
        a = float(np.exp(-2 * np.pi * f / TAKT))
        return (1 - a) * a ** np.arange(int(7 * TAKT / (2 * np.pi * tief)) + 1)
    return (glatt(hoch) - glatt(tief)).astype(np.float32)


def _normiert(x, halb=0.15):
    return (x / (x + halb)).astype(np.float32)


class _Gleitend:
    """Gleitendes Mittel 1. Ordnung, Stück für Stück exakt (Schleife über 10-ms-Schritte)."""

    def __init__(self, zeit_s):
        self.a = float(np.exp(-1.0 / (zeit_s * TAKT)))
        self.z = None

    def __call__(self, x):
        z = np.zeros(x.shape[:-1], np.float32) if self.z is None else self.z
        y = np.empty_like(x, dtype=np.float32)
        for t in range(x.shape[-1]):
            z = self.a * z + (1 - self.a) * x[..., t]
            y[..., t] = z
        self.z = z
        return y


class Hoerkern:
    """Kern der Hörrinde (links oder rechts). Eingang thal>links bzw. thal>rechtsr (1 ms), Ausgang alle 10 ms."""

    def __init__(self, seite="links", orte=64, efferenz_daempfung=0.7, auswahl_breite=6, auswahl_staerke=0.5,
                 gewoehnung_s=1.0, gewoehnung_staerke=0.7):
        p = SEITEN[seite]
        self.seite, self.raten, self.skalen = seite, p["raten"], p["skalen"]
        self.orte = orte
        okt = _oktaven(orte)
        self._S = [_tonfilter(s, okt) for s in self.skalen]
        self._T = [_zeitfilter(r) for r in self.raten]
        self._huelle_h = _bandpass_kausal(*p["huelle_hz"])
        self.efferenz_daempfung = efferenz_daempfung
        self.gewoehnung_s, self.gewoehnung_staerke = gewoehnung_s, gewoehnung_staerke
        self.auswahl_breite, self.auswahl_staerke = auswahl_breite, auswahl_staerke
        mitte = np.log(F0_BEREICH[0]) + (np.arange(TONHOEHE_ZELLEN) + 0.5) / TONHOEHE_ZELLEN * np.log(F0_BEREICH[1] / F0_BEREICH[0])
        self.tonhoehe_mitten_hz = np.exp(mitte).astype(np.float32)
        self.neu()

    @property
    def filter_namen(self):
        return [(r, s, w) for r in self.raten for s in self.skalen for w in ("auf", "ab")]

    def neu(self):
        self._block = Blockmittel(10)
        self._falt = {(i, j, k): FaltStrom(h) for i in range(len(self._S)) for j in range(len(self._T))
                      for k, h in enumerate((self._T[j].real, self._T[j].imag))}
        self._falt_huelle = FaltStrom(self._huelle_h)
        self._aktiv_lang = _Gleitend(0.1)
        self._gewoehnung = _Gleitend(self.gewoehnung_s)
        self._s = None

    def _spektrotemporal(self, x):
        """x (orte, n) -> (orte, filter, n) Stärke je Rate, Skala und Richtung."""
        aus = []
        for i, S in enumerate(self._S):
            yr, yi = S.real @ x, S.imag @ x
            for j in range(len(self._T)):
                tr, ti = self._falt[(i, j, 0)], self._falt[(i, j, 1)]
                # vier reelle Faltungen; FaltStrom merkt sich je Eingang den Nachhall, darum je Paar eigene Kopien
                rr, ri = tr(np.concatenate([yr, yi])), ti(np.concatenate([yr, yi]))
                trr, tri = rr[:self.orte], rr[self.orte:]
                tir, tii = ri[:self.orte], ri[self.orte:]
                z1 = np.hypot(trr - tii, tri + tir)          # eine Wanderrichtung
                z2 = np.hypot(trr + tii, tri - tir)          # die andere
                aus += [z1, z2]
        return np.stack(aus, 1)

    def __call__(self, an_rinde, tonhoehe_lage=None, tonhoehe_klarheit=None, efferenz=None, von_oben=None):
        """an_rinde (orte, ms) 0..1 vom Thalamus; tonhoehe_lage/klarheit je 10 ms 0..1 (nur rechts genutzt);
        efferenz (n10,) oder Zahl 0..1 = eigene Stimme erwartet (hemmend); von_oben (orte,) 0..2 Rückmeldung des Gürtels.
        -> {"spektrotemporal": (orte, filter, n10), "aktivitaet": (orte, n10), "huelle": (n10,),
            "an_thal": (orte, n10) Verstärkung 0..2 für Thalamus und Hügel, "tonhoehe_karte": (24, n10) nur rechts}"""
        x = self._block(np.asarray(an_rinde, np.float32))
        n = x.shape[-1]
        if n:     # Gewöhnung je Ort (Eingangssynapsen ermüden): Wiederholtes schwächer, Abweichendes voll
            s = np.concatenate([np.zeros((self.orte, 1), np.float32) if self._s is None else self._s,
                                self._gewoehnung(x * 8)], 1)
            self._s = s[:, -1:]
            s = s[:, :-1]
            x = x * (1 - self.gewoehnung_staerke * s / (s + 0.25))
        st = self._spektrotemporal(x) if n else np.zeros((self.orte, 2 * len(self.raten) * len(self.skalen), 0), np.float32)
        hemm = 1.0
        if efferenz is not None:
            hemm = 1 - self.efferenz_daempfung * np.clip(np.asarray(efferenz, np.float32), 0, 1)
        if von_oben is not None:
            st = st * np.asarray(von_oben, np.float32).reshape(self.orte, 1, -1)
        st = _normiert(st) * hemm
        aktiv = _normiert(x, 0.1) * hemm               # Ortskarte (Tonotopie): wie stark jeder Ort gerade antwortet
        if von_oben is not None:
            aktiv = aktiv * np.asarray(von_oben, np.float32).reshape(self.orte, -1)
        huelle = self._falt_huelle(x.mean(0, keepdims=True))[0] if n else np.zeros(0, np.float32)
        huelle = np.clip(huelle * 4, 0, 1) * hemm
        lang = self._aktiv_lang(aktiv)
        nachbarn = _ueber_orte(lang, self.auswahl_breite) if n else lang
        an_thal = 1 + self.auswahl_staerke * (lang - nachbarn) / (np.maximum(lang, nachbarn) + 0.05)
        aus = {"spektrotemporal": st.astype(np.float32), "aktivitaet": aktiv.astype(np.float32),
               "huelle": np.asarray(huelle, np.float32), "an_thal": an_thal.astype(np.float32)}
        if self.seite == "rechts":
            karte = np.zeros((TONHOEHE_ZELLEN, 0), np.float32)
            if tonhoehe_lage is not None and len(tonhoehe_lage):
                lage = np.asarray(tonhoehe_lage, np.float32)
                klar = np.ones_like(lage) if tonhoehe_klarheit is None else np.asarray(tonhoehe_klarheit, np.float32)
                zellen = (np.arange(TONHOEHE_ZELLEN) + 0.5) / TONHOEHE_ZELLEN
                karte = np.exp(-(zellen[:, None] - lage[None, :]) ** 2 / (2 * (0.6 / TONHOEHE_ZELLEN) ** 2)) * klar[None, :]
            aus["tonhoehe_karte"] = karte.astype(np.float32)
        return aus


class Guertel:
    """Hörgürtel (links oder rechts). Eingang: Kern (aktivitaet, je 10 ms) und breiter Thalamus-Weg zh_mgd (1 ms)."""

    def __init__(self, seite="links", orte=64, breiten_okt=(0.33, 0.67, 1.33)):
        self.seite, self.orte = seite, orte
        self.okt = _oktaven(orte)
        self.breiten = breiten_okt
        self.gleiten = SEITEN[seite]["gleiten_okt_je_10ms"]
        self._matrizen = {}
        self.neu()

    @property
    def merkmal_namen(self):
        n = [f"breit_{b}" for b in self.breiten]
        n += [f"{r}_{g}" for g in self.gleiten for r in ("auf", "ab")]
        return n + ["breiter_weg"]

    def neu(self):
        self._vorher = None
        self._vorher_karte = None
        self._block = Blockmittel(10)

    def _verschoben(self, a, d):
        """Aktivität an Ort (Oktave + d), zwischen den Orten eingeschoben; außerhalb 0."""
        if d not in self._matrizen:
            self._matrizen[d] = np.stack([np.interp(self.okt + d, self.okt, e, left=0, right=0)
                                          for e in np.eye(self.orte)], 1).astype(np.float32)
        return self._matrizen[d] @ a

    def __call__(self, aktivitaet, an_guertel=None, tonhoehe_karte=None, aufmerksamkeit=1.0, von_oben=None):
        """aktivitaet (orte, n10) vom Kern; an_guertel (orte, ms) vom breiten Thalamus-Weg; tonhoehe_karte (24, n10)
        nur rechts; aufmerksamkeit 0..2 (Zahl oder je 10 ms); von_oben (orte,) 0..2 Rückmeldung des Parabelts.
        -> {"muster": (orte, merkmale, n10) 0..1, "melodie": (2, n10) auf/ab (nur rechts)}"""
        a = np.asarray(aktivitaet, np.float32)
        n = a.shape[1]
        m = []
        for b in self.breiten:                    # Kombination: erst aktiv, wenn unten, Mitte UND oben aktiv sind
            punkte = np.stack([self._verschoben(a, d) for d in np.linspace(-b / 2, b / 2, 5)])
            m.append(np.mean(np.maximum(punkte, 1e-4) ** -4.0, 0) ** -0.25)    # weiches Minimum (UND)
        davor = np.concatenate([np.zeros((self.orte, 1), np.float32) if self._vorher is None else self._vorher, a], 1)
        for g in self.gleiten:                    # Bewegung zwischen Nachbarorten von einem 10-ms-Schritt zum nächsten
            alt, jetzt = davor[:, :-1], davor[:, 1:]
            auf = self._verschoben(alt, -g) * jetzt - alt * self._verschoben(jetzt, -g)
            ab = self._verschoben(alt, g) * jetzt - alt * self._verschoben(jetzt, g)
            m += [np.sqrt(np.clip(auf, 0, None)) * 2, np.sqrt(np.clip(ab, 0, None)) * 2]
        self._vorher = davor[:, -1:]
        breit = self._block(np.asarray(an_guertel, np.float32)) if an_guertel is not None else np.zeros_like(a)
        assert breit.shape[1] == n, "Kern und breiter Thalamus-Weg müssen dieselben Millisekunden bekommen"
        m.append(breit)
        muster = np.stack(m, 1) * np.clip(np.asarray(aufmerksamkeit, np.float32), 0, 2)
        if von_oben is not None:
            muster = muster * np.asarray(von_oben, np.float32).reshape(self.orte, 1, -1)
        aus = {"muster": np.clip(muster, 0, 1).astype(np.float32)}
        if self.seite == "rechts":
            mel = np.zeros((2, n), np.float32)
            if tonhoehe_karte is not None:
                k = np.asarray(tonhoehe_karte, np.float32)
                vk = np.concatenate([np.zeros((k.shape[0], 1), np.float32) if self._vorher_karte is None
                                     else self._vorher_karte, k], 1)
                alt, jetzt = vk[:, :-1], vk[:, 1:]
                auf = (alt[:-1] * jetzt[1:] - alt[1:] * jetzt[:-1]).sum(0)
                mel = np.stack([np.clip(auf * 20, 0, 1), np.clip(-auf * 20, 0, 1)]).astype(np.float32)
                self._vorher_karte = vk[:, -1:]
            aus["melodie"] = mel
        return aus


class Parabelt:
    """Parabelt (links oder rechts): Gürtelmuster über 50/100/200/400 ms zusammengefasst, Orte in Gruppen."""

    def __init__(self, seite="links", gruppe=4, fenster_s=(0.05, 0.1, 0.2, 0.4)):
        self.seite, self.gruppe, self.fenster = seite, gruppe, fenster_s
        self.neu()

    def neu(self):
        self._gl = [_Gleitend(f) for f in self.fenster]

    def __call__(self, muster, melodie=None):
        """muster (orte, merkmale, n10) vom Gürtel, melodie (2, n10) nur rechts.
        -> {"folge": (gruppen*merkmale [+2], fenster, n10) 0..1}"""
        C, M, n = muster.shape
        g = muster.reshape(C // self.gruppe, self.gruppe, M, n).mean(1).reshape(C // self.gruppe * M, n)
        if melodie is not None:
            g = np.concatenate([g, np.asarray(melodie, np.float32)])
        folge = np.stack([gl(g) for gl in self._gl], 1)
        return {"folge": np.clip(folge, 0, 1).astype(np.float32)}
