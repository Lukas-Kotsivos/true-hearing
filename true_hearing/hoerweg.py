"""Der ganze Hörweg in einem Durchgang.

  Mikrofon(e) -> Außenohr -> Schnecke -> Hörnerv
             -> Hirnstamm (Schneckenkern: Einsätze, Lücken | Olive: Richtung bei 2+ Mikrofonen |
                           Colliculus: Takt-Filter, Grundton, Schreck)
             -> Thalamus (Tor, Gewöhnung, Nebenweg zum Mandelkern)
             -> Hörrinde links (WAS: Silben, Tempo, Rhythmus, Lautbild) + Wortfeld (Spracherkennung, bekommt das volle Signal)
             -> Hörrinde rechts (WIE: Tonhöhe, Satzmelodie, Melodie, Klangfarbe, Erregung)
             -> Balken-Werte (schnell: Betonung, Frage, Tempo; langsam: Grundton)

Funktion nachgebildet, nicht der organische Aufbau.
"""
import time

import numpy as np

from .signal import RATE, db, verkleinern
from .ohr import Aussenohr, Schnecke, Hoernerv
from .hirnstamm import Schneckenkern, Olive, Colliculus
from .thalamus import Thalamus
from .rinde import RindeLinks, RindeRechts

H_RATE = 1000


class Hoerweg:
    def __init__(self, rate=RATE, wortfeld=None, mandelkern=None, aussenohr=True, musikgedaechtnis=None):
        self.rate = rate
        self.aussenohr = Aussenohr(rate) if aussenohr else None
        self.schnecke = Schnecke(rate=rate)
        self.nerv = Hoernerv()
        self.kern = Schneckenkern(H_RATE)
        self.olive = Olive(rate)
        self.colliculus = Colliculus(rate, H_RATE)
        self.thalamus = Thalamus(mandelkern=mandelkern)
        self.links = RindeLinks(H_RATE)
        self.rechts = RindeRechts()
        self.musik = musikgedaechtnis    # Melodie-Gedächtnis (true_hearing.musik), erkennt Lieder
        self.wortfeld = wortfeld          # callable(audio_float32, rate) -> Text, z. B. Spracherkennungsdienst
        self.gewohnt = {"lautheit_db": None, "spanne": None, "tempo": None}

    def __call__(self, audio, rate=None, mikrofone=None, mit_lautbild=False, mit_verlauf=False):
        """audio: mono float32 (oder (kanaele, proben) bei mehreren Mikrofonen). -> Ergebnis-Wörterbuch."""
        t0 = time.time()
        rate = rate or self.rate
        a = np.asarray(audio, dtype=np.float32)
        richtung = None
        if a.ndim == 2:
            if a.shape[0] >= 2:
                richtung = self.olive.richtung(a[0], a[1])   # mehr als 2 Mikrofone: später Paare zusammenfassen
            a = a.mean(0)
        if rate != self.rate:
            raise ValueError(f"Bitte {self.rate} Hz liefern (bekommen {rate})")
        roh = a
        if a.size < self.rate // 10:
            return {"leer": True}
        if self.aussenohr is not None:
            a = self.aussenohr(a)
        hz = self.schnecke(a)
        huellen = Schnecke.huellen(hz, self.rate, H_RATE)
        nerv = self.nerv(huellen)
        sammel, einsatz = self.kern.einsaetze(huellen)
        luecken = self.kern.luecken(huellen)
        modul = self.colliculus.modulation(huellen)
        zeiten, f0, klar = self.colliculus.periodizitaet(hz)
        schreck = self.colliculus.schreck(huellen)
        kurz = db(verkleinern(roh ** 2, self.rate // 100))             # 10-ms-Pegel des Rohsignals
        schreck = [t for t in schreck if kurz[min(len(kurz) - 1, int(t * 100)):int(t * 100) + 3].max(initial=-100) > -15]
        lautheit = float(np.percentile(db(verkleinern(roh ** 2, self.rate // 100)), 95))
        durchlass = self.thalamus.tor(huellen)
        notfall = self.thalamus.nebenweg(schreck, lautheit)

        # Stimme an: dort, wo Grundton klar ist ODER Sprachhülle hoch (auf Hüllen-Takt umrechnen)
        stimme = np.repeat(klar > 0.3, H_RATE // 100)
        stimme = np.pad(stimme, (0, max(0, huellen.shape[1] - stimme.size)))[:huellen.shape[1]]
        stimme = np.convolve(stimme.astype(float), np.ones(60) / 60, "same") > 0.05
        links = self.links.silben(huellen, einsatz, stimme)
        st = self.rechts.tonhoehe_lang(f0, klar)
        melodie_satz = self.rechts.satzmelodie(st)
        melodie = self.rechts.melodie(st)
        farbe = self.rechts.klangfarbe(huellen)

        g = self.gewohnt
        rel = {}
        for k, v in (("lautheit_db", lautheit), ("spanne", melodie_satz["spanne_halbtoene"]), ("tempo", links["tempo_silben_s"])):
            rel[k] = 0.0 if g[k] is None else float(v - g[k])
        erregung = float(np.clip(0.45 * rel["lautheit_db"] / 8 + 0.35 * rel["spanne"] / 3 + 0.2 * rel["tempo"] / 1.5, -1, 1))

        text = None
        if self.wortfeld is not None and durchlass > 0.05:
            try:
                text = self.wortfeld(roh, self.rate)          # Wortfeld bekommt das volle Signal (siehe Doku)
            except Exception as ex:                             # Wortfeld nicht erreichbar: ehrlich leer
                text = None
                links["wortfeld_fehler"] = repr(ex)

        if self.musik is not None:
            from .musik import Melodiegedaechtnis
            form = Melodiegedaechtnis.form_aus_rinde(melodie)
            lied = self.musik.erkennen(form, text=text) if len(form["schritte"]) >= 2 or text else None
        else:
            form, lied = None, None

        ergebnis = {
            "dauer_s": round(roh.size / self.rate, 2),
            "thalamus": {"durchlass": round(durchlass, 3), "nebenweg": notfall},
            "hirnstamm": {"richtung": richtung, "luecken": luecken[:50], "modulation": modul, "schreck_s": schreck,
                          "nerv_anteil_aktiv": {k: round(float(v.mean()), 3) for k, v in nerv.items()}},
            "links": {**links, "text": text},
            "rechts": {"satzmelodie": melodie_satz, "melodie": melodie, "klangfarbe": farbe.round(3).tolist(),
                       "lied": lied, "melodie_form": form, "lautheit_dbfs": round(lautheit, 1), "erregung": round(erregung, 3),
                       "stimmhaft_anteil": round(float(np.isfinite(st).mean()) if st.size else 0.0, 3)},
            "rechenzeit_ms": None,
        }
        if mit_verlauf:
            schritt = max(1, len(st) // 600)
            ergebnis["verlauf"] = {"zeit_s": [round(float(t), 3) for t in zeiten[::schritt]],
                                   "halbtoene": [None if not np.isfinite(v) else round(float(v), 2) for v in st[::schritt]],
                                   "einsatz": [round(float(v), 3) for v in einsatz[::10]], "einsatz_rate": H_RATE / 10}
        if mit_lautbild:
            ergebnis["links"]["lautbild"] = self.links.lautbild(huellen)
        ergebnis["balken"] = self.balken(ergebnis)
        ergebnis["zusammen"] = self.zusammenfuehren(ergebnis)
        ergebnis["rechenzeit_ms"] = round((time.time() - t0) * 1000, 1)
        return ergebnis

    @staticmethod
    def balken(e):
        """Fertige Ergebnisse für den Balken (keine Rohdaten), Werte -1..1.
        schnell: was den Satz sofort färbt; langsam: Grundton der Stimme."""
        sm = e["rechts"]["satzmelodie"]
        return {"schnell": {"frage_ton": 1.0 if sm["ende"] == "steigend" else (-1.0 if sm["ende"] == "fallend" else 0.0),
                            "lebhaft": float(np.clip((sm["spanne_halbtoene"] - 4) / 4, -1, 1)),
                            "tempo": float(np.clip((e["links"]["tempo_silben_s"] - 4.5) / 2, -1, 1)),
                            "erregung": e["rechts"]["erregung"],
                            "schreck": 1.0 if e["thalamus"]["nebenweg"] else 0.0},
                "langsam": {"lautheit": float(np.clip((e["rechts"]["lautheit_dbfs"] + 26) / 10, -1, 1)),
                            "durchlass": e["thalamus"]["durchlass"]}}

    @staticmethod
    def zusammenfuehren(e):
        """Beide Hälften zusammen, wie nach dem Balken: was gesagt wurde (links) und wie (rechts) ergeben erst
        gemeinsam den Sinn. Beispiel: "Du kommst morgen" mit steigendem Ende ist eine Frage, obwohl kein Fragewort
        drin ist; gesungene Wörter plus Melodie ergeben das Lied."""
        text = (e["links"].get("text") or "").strip()
        woerter = [w.strip(".,!?;:\"'").lower() for w in text.split()]
        sm, b, r = e["rechts"]["satzmelodie"], e["balken"]["schnell"], e["rechts"]
        frage_wort = bool(woerter) and woerter[0] in FRAGEWOERTER
        frage_text = text.endswith("?") or frage_wort
        frage_ton = b["frage_ton"] > 0
        if frage_text or frage_ton:
            satzart, quelle = "frage", ("beide" if frage_text and frage_ton else "worte" if frage_text else "tonfall")
        elif b["erregung"] > 0.5 and sm["ende"] == "fallend":
            satzart, quelle = "ausruf", "tonfall"
        else:
            satzart, quelle = "aussage", "beide" if text else "tonfall"
        # Singen und Summen halten Töne, Sprechen gleitet: gezählt werden nur gehaltene Töne (ab 150 ms)
        gehalten = [n for n in r["melodie"].get("noten", []) if n["dauer_s"] >= 0.15]
        singt = len(gehalten) >= 4 and r["stimmhaft_anteil"] >= 0.6
        art = ("gesungen" if len(woerter) >= 2 else "gesummt") if singt else ("gesprochen" if text else "ton")
        if singt:
            satzart, quelle = "lied", "tonfall"
        mit_ton = text
        if text and art == "gesprochen" and text[-1] not in "?!":
            if satzart in ("frage", "ausruf"):
                mit_ton = text.rstrip(".") + {"frage": "?", "ausruf": "!"}[satzart]
        lied = r.get("lied") or {}
        return {"text_mit_ton": mit_ton or None, "satzart": satzart, "satzart_aus": quelle,
                "nur_am_ton_erkannt": satzart == "frage" and quelle == "tonfall",
                "art": art, "lied": lied.get("erkannt") or lied.get("vermutung"),
                "lied_aus": None if not (lied.get("erkannt") or lied.get("vermutung")) else
                ("melodie und worte" if lied["kandidaten"][0].get("text") and lied["kandidaten"][0]["melodie"] > 0.3
                 else "worte" if lied["kandidaten"][0].get("text") else "melodie"),
                "stimmung": {"erregung": b["erregung"], "lebhaft": b["lebhaft"]}}

    def gewoehnen(self, ergebnis, rate=0.1):
        """Nach einer Aufnahme seiner Stimme: so klingt er gewöhnlich (für Erregung relativ zu ihm)."""
        werte = {"lautheit_db": ergebnis["rechts"]["lautheit_dbfs"], "spanne": ergebnis["rechts"]["satzmelodie"]["spanne_halbtoene"],
                 "tempo": ergebnis["links"]["tempo_silben_s"]}
        for k, v in werte.items():
            self.gewohnt[k] = v if self.gewohnt[k] is None else self.gewohnt[k] + rate * (v - self.gewohnt[k])


FRAGEWOERTER = {"wer", "was", "wann", "wo", "wie", "warum", "wieso", "weshalb", "welche", "welcher", "welches", "wohin",
                "woher", "wozu", "womit", "worüber", "wieviel", "who", "what", "when", "where", "why", "how", "which"}


def hoeren(audio, rate=RATE, **kw):
    return Hoerweg(rate=rate)(audio, rate, **kw)
