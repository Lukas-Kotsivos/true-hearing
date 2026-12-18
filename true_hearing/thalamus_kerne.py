# ===== VERBINDUNGEN (automatisch aus netz.txt, nicht von Hand ändern) =====
# Modul: Tor und Gewöhnung (thal), Stand im Hörweg: gebaut, Rechenschritt Thalamus
# Läuft: einmal, Mitte (ein Mikrofon); in der Karte mit zwei Hälften zweimal (Endung __l und __r)
#
# BEKOMMT VON (7 Modulen):
#   <- Schnecke (schnecke): Hüllkurven fürs Tor  [Umweg der alten Anima, nicht verdrahtet]
#   <- Einsätze und Lücken (kern): Einsätze (Nebenweg)  [im Hörweg noch nicht angelegt]
#   <- Takt, Grundton, Knall (colli): Takt, Grundton, Knall  [verbunden, wirkt, Takt schnell, aktivitaet, erregend, physikalisch, 516 Kanäle, Felder profil, einsatz, lautheit, modulation, tonhoehe, seite]
#   <- Wachheit und Alarm (hs_lc): Hören schärfen  [im Hörweg noch nicht angelegt]
#   <- Thalamus-Torschale (rtn): Tor fürs Hören enger oder weiter  [verbunden, im selben Rechenschritt, Takt schnell, stellend, 1 Kanäle, Felder tor]
#   <- Silben und Tempo (links): Rückmeldung aus Schicht 6, Erwartung  [verbunden, wirkt, Takt mittel, stellend, 64 Kanäle, Felder rinde_verstaerkung]
#   <- Tonhöhe und Erregung (rechtsr): Rückmeldung aus Schicht 6  [verbunden, wirkt, Takt mittel, stellend, 64 Kanäle, Felder rinde_verstaerkung]
#
# SCHICKT AN (3 Module):
#   -> Silben und Tempo (links): Hörsignal  [verbunden, wirkt, Takt schnell, aktivitaet, 64 Kanäle, Felder an_rinde]
#   -> Tonhöhe und Erregung (rechtsr): Hörsignal  [verbunden, wirkt, Takt schnell, aktivitaet, 66 Kanäle, Felder an_rinde, tonhoehe_lage, tonhoehe_klarheit]
#   -> Thalamus-Torschale (rtn): Kopie des Hörsignals an die Torschale  [im Hörweg noch nicht angelegt]
#
# ------------------------------------------------------------
# Modul: Notfall-Nebenweg (neben), Stand im Hörweg: gebaut, Rechenschritt Thalamus
# Läuft: einmal, Mitte (ein Mikrofon); in der Karte mit zwei Hälften zweimal (Endung __l und __r)
#
# BEKOMMT VON (4 Modulen):
#   <- Einsätze und Lücken (kern): Einsätze, kurzer Weg  [im Hörweg noch nicht angelegt]
#   <- Takt, Grundton, Knall (colli): Knall, Lautstärke  [verbunden, wirkt, Takt schnell, aktivitaet, erregend, 65 Kanäle, Felder einsatz, lautheit]
#   <- Thalamus-Torschale (rtn): Tor für den Notfallweg  [im Hörweg noch nicht angelegt]
#   <- Silben und Tempo (links): Rückmeldung aus Schicht 6  [im Hörweg noch nicht angelegt]
#
# SCHICKT AN (3 Module):
#   -> Mandelkern (mandel): Knall, kurzer Weg  [verbunden, wirkt, Takt schnell, erregend, 1 Kanäle, Felder schnellweg, Verzögerung laut Karte etwa 12 ms bei der Ratte, der Rindenweg braucht etwa doppelt so lange (Quirk, Repa und LeDoux 1995)]
#   -> Eingang des Mandelkerns (li_la): Knall, kurzer Weg  [im Hörweg noch nicht angelegt]
#   -> Thalamus-Torschale (rtn): Kopie an die Torschale  [im Hörweg noch nicht angelegt]
#
# ------------------------------------------------------------
# Modul: Thalamus-Torschale (rtn), Stand im Hörweg: gebaut, Rechenschritt Thalamus
# Läuft: einmal, Mitte (ein Mikrofon); in der Karte mit zwei Hälften zweimal (Endung __l und __r)
#
# BEKOMMT VON (26 Modulen):
#   <- Weck-Netz (hs_retik): Torschale lösen  [Steckplatz (Ruhewert 1), Takt langsam, stellend, 1 Kanäle, Felder wach]
#   <- Wach- und Weichenkern (hs_ppt): Torschale lösen  [im Hörweg noch nicht angelegt]
#   <- Tor und Gewöhnung (thal): Kopie des Hörsignals an die Torschale  [im Hörweg noch nicht angelegt]
#   <- Hör-Tor für den Gürtel (zh_mgd): Kopie an die Torschale  [im Hörweg noch nicht angelegt]
#   <- Notfall-Nebenweg (neben): Kopie an die Torschale  [im Hörweg noch nicht angelegt]
#   <- Seh-Tor (sehen): Kopie des Bildes an die Torschale  [im Hörweg noch nicht angelegt]
#   <- Mund und Gesicht spüren (zh_vpm): Kopie an die Torschale  [im Hörweg noch nicht angelegt]
#   <- Geschmacks-Tor (zh_vpmpc): Kopie an die Torschale  [im Hörweg noch nicht angelegt]
#   <- Körpergefühl-Tor (zh_vmpo): Kopie an die Torschale  [im Hörweg noch nicht angelegt]
#   <- Körper und Atem spüren (zh_vpl): Kopie an die Torschale  [im Hörweg noch nicht angelegt]
#   <- Bewegungs-Tor (zh_vavl): Kopie an die Torschale  [im Hörweg noch nicht angelegt]
#   <- Kleinhirn-Tor (zh_vlp): Kopie an die Torschale  [im Hörweg noch nicht angelegt]
#   <- Denk-Thalamus (mdthal): Kopie an die Torschale  [im Hörweg noch nicht angelegt]
#   <- Seh-Kissen (pulvinar): Kopie an die Torschale  [im Hörweg noch nicht angelegt]
#   <- Erinnerungs-Tor vorn (zh_ant): Kopie an die Torschale  [im Hörweg noch nicht angelegt]
#   <- Seh-Scheitel-Tor (zh_lp): Kopie an die Torschale  [im Hörweg noch nicht angelegt]
#   <- Weckruf für die Auswahl (zh_cm): Kopie an die Torschale  [im Hörweg noch nicht angelegt]
#   <- Mandelkern (mandel): aufhorchen  [im Hörweg noch nicht angelegt]
#   <- Bremse außen (gpe): hemmt die Thalamus-Torschale  [im Hörweg noch nicht angelegt]
#   <- Belohnungs-Ausgang (bg_vp): Tor stellen  [im Hörweg noch nicht angelegt]
#   <- Acetylcholin-Kern (ach): Tor öffnen  [im Hörweg noch nicht angelegt]
#   <- Weck-Zellen Vorderhirn (bg_wachbf): Tor fürs Wachsein  [im Hörweg noch nicht angelegt]
#   <- Silben und Tempo (links): Tor stellen  [im Hörweg noch nicht angelegt]
#   <- Aufmerksamkeit lenken (aufm): hinhören, hinsehen  [Steckplatz (Ruhewert 1), Takt langsam, stellend, 1 Kanäle, Felder aufmerksamkeit]
#   <- Sehrinde (sehrinde): Tor stellen  [im Hörweg noch nicht angelegt]
#   <- Tiefschlaf-Welle (nz_langsamwelle): Spindeln auslösen  [im Hörweg noch nicht angelegt]
#
# SCHICKT AN (13 Module):
#   -> Tor und Gewöhnung (thal): Tor fürs Hören enger oder weiter  [verbunden, im selben Rechenschritt, Takt schnell, stellend, 1 Kanäle, Felder tor]
#   -> Hör-Tor für den Gürtel (zh_mgd): Tor für Klangmuster enger oder weiter  [im Hörweg noch nicht angelegt]
#   -> Notfall-Nebenweg (neben): Tor für den Notfallweg  [im Hörweg noch nicht angelegt]
#   -> Seh-Tor (sehen): Tor fürs Sehen enger oder weiter  [im Hörweg noch nicht angelegt]
#   -> Seh-Kissen (pulvinar): Tor für den Sehblick enger oder weiter  [im Hörweg noch nicht angelegt]
#   -> Seh-Scheitel-Tor (zh_lp): Tor für Blickziele  [im Hörweg noch nicht angelegt]
#   -> Denk-Thalamus (mdthal): Tor für Gedanken enger oder weiter  [im Hörweg noch nicht angelegt]
#   -> Bewegungs-Tor (zh_vavl): Tor fürs Sprechen enger oder weiter  [im Hörweg noch nicht angelegt]
#   -> Kleinhirn-Tor (zh_vlp): Tor für den Kleinhirn-Takt  [im Hörweg noch nicht angelegt]
#   -> Mund und Gesicht spüren (zh_vpm): Tor fürs Mundgefühl  [im Hörweg noch nicht angelegt]
#   -> Erinnerungs-Tor vorn (zh_ant): Tor fürs Erinnern  [im Hörweg noch nicht angelegt]
#   -> Weckruf für die Auswahl (zh_cm): Tor für den Weckruf  [im Hörweg noch nicht angelegt]
#   -> Tiefschlaf-Welle (nz_langsamwelle): Schlafspindeln im Auf-Zustand  [im Hörweg noch nicht angelegt]
#
# ------------------------------------------------------------
# Modul: Hör-Tor für den Gürtel (zh_mgd), Stand im Hörweg: gebaut, Rechenschritt Thalamus
# Läuft: einmal, Mitte (ein Mikrofon); in der Karte mit zwei Hälften zweimal (Endung __l und __r)
#
# BEKOMMT VON (6 Modulen):
#   <- Takt, Grundton, Knall (colli): Klangmuster aus der Hügelrinde  [verbunden, wirkt, Takt schnell, aktivitaet, 64 Kanäle, Felder profil]
#   <- Thalamus-Torschale (rtn): Tor für Klangmuster enger oder weiter  [im Hörweg noch nicht angelegt]
#   <- Lautmuster links (sl_guertel_l): Rückmeldung aus Schicht 6 und Treiber aus Schicht 5  [im Hörweg noch nicht angelegt]
#   <- Lautfolgen links (sl_parabelt_l): Rückmeldung aus Schicht 6  [im Hörweg noch nicht angelegt]
#   <- Klangmuster rechts (sl_guertel_r): Rückmeldung aus Schicht 6 und Treiber aus Schicht 5  [im Hörweg noch nicht angelegt]
#   <- Klangfolgen rechts (sl_parabelt_r): Rückmeldung aus Schicht 6  [im Hörweg noch nicht angelegt]
#
# SCHICKT AN (6 Module):
#   -> Lautmuster links (sl_guertel_l): Klangmuster, links  [verbunden, wirkt, Takt schnell, aktivitaet, 64 Kanäle, Felder an_guertel]
#   -> Klangmuster rechts (sl_guertel_r): Klangmuster, rechts  [verbunden, wirkt, Takt schnell, aktivitaet, 64 Kanäle, Felder an_guertel]
#   -> Lautfolgen links (sl_parabelt_l): Lautfolgen, Nebenweg  [im Hörweg noch nicht angelegt]
#   -> Klangfolgen rechts (sl_parabelt_r): Klangfolgen, Nebenweg  [im Hörweg noch nicht angelegt]
#   -> Thalamus-Torschale (rtn): Kopie an die Torschale  [im Hörweg noch nicht angelegt]
#   -> Geräusche erkennen (sl_geraeusche): Klang, Nebenweg  [im Hörweg noch nicht angelegt]
# ===== ENDE VERBINDUNGEN =====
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
- Rückmeldung von der Hörrinde (Schicht 6): Verstärkung je Ort (Steckplatz, bis dahin 1). Solange es einen Thalamus
  für beide Seiten gibt, wird die Rückmeldung beider Hörrinden malgenommen.
- Dorsaler Teil (zh_mgd): breit abgestimmt (über ±4 Orte gesammelt), speist den Hörgürtel.
- Tonhöhe wird für die Rinde auf 0..1 umgerechnet: Lage logarithmisch 70 Hz = 0 bis 600 Hz = 1, Klarheit 0..1
  (ohne Grundton: Lage 0, Klarheit 0).
"""
import numpy as np

from .hirnstamm.schneckenkern_zellen import _ueber_orte

F0_BEREICH = (70.0, 600.0)


def tonhoehe_umrechnen(f0_hz, klarheit):
    f0 = np.asarray(f0_hz, np.float32)
    da = np.isfinite(f0)
    lage = np.where(da, np.log(np.clip(np.where(da, f0, F0_BEREICH[0]), *F0_BEREICH) / F0_BEREICH[0])
                    / np.log(F0_BEREICH[1] / F0_BEREICH[0]), 0.0)
    return lage.astype(np.float32), np.where(da, np.clip(klarheit, 0, 1), 0.0).astype(np.float32)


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
        """profil (orte, ms) 0..1 vom Hügel, einsatz (orte, ms) erste Einsätze, tonhoehe = (f0_hz, klarheit) je 10 ms.
        -> {"an_rinde": (orte, ms) 0..1, "neuheit": (ms,) wie neu das Gehörte ist 0..1,
            "schnellweg": (ms,) Meldung an den Mandelkern 0..1}"""
        C, n = profil.shape
        s = np.zeros(C, np.float32) if self._speicher is None else self._speicher
        weiter = np.empty_like(profil)
        for t in range(n):                       # 1 kHz, Schleife über Millisekunden
            weiter[:, t] = profil[:, t] * (1 - self.g * s / (s + 0.25))     # teilend: Reihenfolge der Orte bleibt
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
        lage = klar = None
        if tonhoehe is not None:
            lage, klar = tonhoehe_umrechnen(*tonhoehe)
            lage, klar = lage * (tor > 0), klar * min(tor, 1.0)
        an_guertel = np.clip(_ueber_orte(weiter, 4) * min(tor, 1.5), 0, 1).astype(np.float32)
        return {"tonhoehe_lage": lage, "tonhoehe_klarheit": klar, "an_guertel": an_guertel, "an_rinde": np.clip(an_rinde, 0, 1).astype(np.float32), "neuheit": np.clip(neuheit, 0, 1).astype(np.float32),
                "schnellweg": schnell.astype(np.float32), "modulation": modulation, "tonhoehe": tonhoehe, "seite": seite}
