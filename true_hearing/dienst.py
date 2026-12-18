"""Testseite und Dienst: http://127.0.0.1:8794
  GET  /            Testseite (Aufnehmen-Knopf, links WAS, rechts WIE)
  POST /hoeren      Aufnahme (webm/ogg/wav, beliebige Rate) -> Ergebnis als JSON
  GET  /stand       läuft der Dienst, ist das Wortfeld erreichbar
  POST /lernen?name=..&text=..   letzte Aufnahme als Lied merken (Melodie-Gedächtnis)
  GET  /lieder      bekannte Lieder
  POST /live/start[?sprecher=name]  fortlaufendes Hören beginnen -> {"id": ..}; mit Namen lernt es die Person
  POST /live/<id>              Ton-Stück (16 kHz, 16 bit, mono, roh) -> neue Meldungen (Wörter, Phrasen, Ende)
  POST /stimme/anlernen?name=x  Stimme einer Person lernen (etwa 30 s Ton)
  POST /live/<id>/das_war?name=x  letzten Redebeitrag dieser Person zuordnen (Stimme dazulernen)
  POST /live/<id>/berichtigt   {"gehoert": .., "richtig": .., "name": optional}: Person hat falsch Verstandenes
                               verbessert; die Anpassung an ihre Stimme lernt die Wörter sofort
  POST /live/<id>/spricht      {"an": true|false, "text": "was Anima sagt"}: Anima spricht gerade (Meldungen
                               "dazwischen", "rueckmeldung"; mit text erkennt das Ohr Animas eigenes Echo: "eigen")
  POST /live/<id>/eigenton?ab_s=0  abgespielter eigener Ton (pcm16, 16 kHz, mono), ab_s = Abspielbeginn ab jetzt:
                               Bezug, um Animas Echo im Mikrofon nicht als Dazwischenreden zu zählen
  POST /live/<id>/formen?...   dasselbe als Glied der Kette: Anschluss ans vorige Stück hält das Ohr selbst,
                               das Ergebnis ist zugleich Animas Efferenzkopie (eigenton, ab_s wie dort)
  POST /formen?text=..&fokus=..&lage_von=..&spann_von=..&lage_bis=..&spann_bis=..&f0_an=..&db_an=..&staerke=..
                               Kleinhirn-Stufe fürs Sprechen: Stück (pcm16) nachformen, Endzustand in X-Ende-F0/X-Ende-DB
  POST /live/<id>/blick        {"auf_mich": true|false|null}: Kamera, sieht die Person Anima an (später)
  POST /live/<id>/ende         Schluss: restliche Meldungen + Auswertung beider Hälften der ganzen Aufnahme
Start: python3 -m true_hearing.dienst   (Port über TRUE_HEARING_PORT)"""
import json, os, re, subprocess, threading, time, uuid
from urllib.parse import parse_qs, urlparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

from .hoerweg import Hoerweg
from .musik import Melodiegedaechtnis
from .wortfeld import Wortfeld

PORT = int(os.environ.get("TRUE_HEARING_PORT", "8794"))
SEITE = os.path.join(os.path.dirname(__file__), "seite.html")
WORTFELD = Wortfeld()
DATEN = os.environ.get("TRUE_HEARING_DATEN", os.path.join(os.path.dirname(os.path.dirname(__file__)), "daten"))
MUSIK = Melodiegedaechtnis(pfad=os.path.join(DATEN, "lieder.json"))
HW = Hoerweg(wortfeld=lambda a, r: WORTFELD(a, r) if WORTFELD.erreichbar() else None, musikgedaechtnis=MUSIK)
LETZTE = {"form": None, "text": None}
LIVE = {}                       # id -> {"strom", "meldungen", "ton", "start"}


def live_wortfeld():
    """Fortlaufendes Wortfeld, wenn auf diesem Rechner eingerichtet (Wortfeld-Venv), sonst None."""
    try:
        from .wortfeld_strom import WortStrom, laden
        laden()
        return lambda melden: WortStrom(melden=melden, vorausschau=int(os.environ.get("TRUE_HEARING_VORAUSSCHAU", "3")))
    except Exception as ex:
        print("fortlaufendes Wortfeld nicht verfügbar:", repr(ex), flush=True)
        return None


STROM_FABRIK = None
STROM_SPERRE = threading.Lock()
LAUFZEIT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "laufzeit")
from .stimmen import Abdruck, Stimmen  # noqa: E402
ABDRUCK = Abdruck(os.environ.get("TRUE_HEARING_STIMMABDRUCK") or os.path.join(
    os.path.expanduser("~/.local/true-hearing"), "stimmabdruck", "voxceleb_resnet34_LM.onnx"))
STIMMEN = Stimmen(os.path.join(LAUFZEIT, "stimmen"))


NACHBAU_ORDNER = os.path.join(os.path.expanduser("~/.local/true-hearing"), "hoerrinde")
NACHBAU = {"wortschatz": None}
LERNSTOFF_MAX_GB = float(os.environ.get("TRUE_HEARING_LERNSTOFF_GB", "3"))


def _wortschatz():
    """Wortschatz der nachgebauten Hörrinde: häufige deutsche Wörter plus Lukas' eigene Sätze (Wortfolgen)."""
    if NACHBAU["wortschatz"] is None:
        from .hoerrinde.kohorte import Wortschatz
        ws = Wortschatz()
        try:
            from wordfreq import top_n_list, zipf_frequency
            for w in top_n_list("de", 50000):
                if w.isalpha():
                    ws.dazu(w, 10 ** zipf_frequency(w, "de") / 1e3)
        except ImportError:
            pass
        for f in ("saetze.txt",):
            pfad = os.path.join(NACHBAU_ORDNER, f)
            if os.path.exists(pfad):
                ws.saetze_lernen(open(pfad, encoding="utf-8").read(), gewicht=50.0)
        NACHBAU["wortschatz"] = ws
    return NACHBAU["wortschatz"]


class NachbauBegleiter:
    """Die nachgebaute Hörrinde hört im Hintergrund mit (eigener Faden), ohne das Hören aufzuhalten. Ihre Wörter gehen
    nur ins Hörprotokoll; bei jedem Redeende wird sie mit der heutigen Erkennung verglichen (Stufe 7: erst umschalten,
    wenn sie gleich gut ist)."""

    def __init__(self, e):
        import queue
        from .hoerrinde.nachbau import Nachbau
        self.e, self.q, self.woerter = e, queue.Queue(maxsize=400), []
        self.nb = Nachbau(os.path.join(NACHBAU_ORDNER, "hoerrinde.pt"), _wortschatz(), self._melden)
        threading.Thread(target=self._lauf, daemon=True).start()

    def _melden(self, m):
        if m["art"] == "wort":
            self.woerter.append(m["wort"])
        if m["art"] in ("wort", "wort_vorab"):
            _protokoll(self.e, [dict(m, art="_nachbau_" + m["art"])])

    def _lauf(self):
        while True:
            art, x = self.q.get()
            try:
                if art == "ton":
                    self.nb.hinein(x)
                elif art == "erwartet":
                    self.nb.erwarten(x)
                elif art == "ende":
                    self.nb.satz_ende()
                    w, self.woerter = self.woerter, []
                    lehrer = re.findall(r"[a-zäöüß]+", x.lower())
                    from .hoerrinde.lernen import abstand
                    _protokoll(self.e, [{"art": "_nachbau_vergleich", "lehrer": " ".join(lehrer), "nachbau": " ".join(w),
                                         "wortfehler": round(abstand(w, lehrer) / max(1, len(lehrer)), 3)}])
            except Exception as ex:                                 # der Nachbau darf das Hören nie stören
                _protokoll(self.e, [{"art": "_nachbau_fehler", "fehler": repr(ex)[:200]}])

    def geben(self, art, x=None):
        try:
            self.q.put_nowait((art, x))
        except Exception:
            pass                                                     # zu langsam: lieber auslassen als stauen


def _lernstoff_speichern(ton, text):
    """Gehörte Sätze anderer (nicht Animas eigene Stimme) mit genau geprüftem Wortlaut, nur auf diesem Rechner, für das
    nächtliche Lernen der Hörrinde. Höchstens TRUE_HEARING_LERNSTOFF_GB (Standard 3 GB)."""
    if os.environ.get("TRUE_HEARING_LERNSTOFF", "an") == "aus" or len(ton) < 16000 or len(text.split()) < 2:
        return
    ordner = os.path.join(LAUFZEIT, "lernstoff", time.strftime("%Y%m%d"))
    os.makedirs(ordner, exist_ok=True)
    gesamt = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(os.path.dirname(ordner)) for f in fs)
    if gesamt > LERNSTOFF_MAX_GB * 1e9:
        return
    import wave
    stempel = time.strftime("%H%M%S") + "-" + uuid.uuid4().hex[:4]
    with wave.open(os.path.join(ordner, stempel + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes((np.clip(ton, -1, 1) * 32767).astype(np.int16).tobytes())
    with open(os.path.join(ordner, stempel + ".txt"), "w", encoding="utf-8") as f:
        f.write(text)


def live_start(sprecher=None):
    global STROM_FABRIK
    from .strom import HoerStrom
    with STROM_SPERRE:
        if STROM_FABRIK is None:
            STROM_FABRIK = live_wortfeld() or False
    kennung = uuid.uuid4().hex[:12]
    meldungen, t0 = [], time.monotonic()

    def melden(m):
        m = dict(m)
        m["t"] = round(time.monotonic() - t0, 3)
        meldungen.append(m)
        nb = LIVE.get(kennung, {}).get("nachbau")
        if nb and m.get("art") == "ende" and m.get("quelle") == "aussen":
            nb.geben("ende", m.get("text") or "")
    genau = (lambda a, r: WORTFELD(a, r)) if WORTFELD.erreichbar() else None
    anpassung = None
    if sprecher:
        from .anpassung import SprecherAnpassung
        anpassung = SprecherAnpassung(sprecher, os.path.join(LAUFZEIT, "sprecher"))
    stimmen = (ABDRUCK, STIMMEN) if ABDRUCK.verfuegbar() else None
    gefuehl = None
    if os.environ.get("TRUE_HEARING_GEFUEHL", "an") != "aus":
        from . import gefuehlston
        if gefuehlston.vorhanden():
            gefuehl = gefuehlston.bewerten
    if STROM_FABRIK:
        strom = HoerStrom(strom=STROM_FABRIK, genau=genau, melden=melden, anpassung=anpassung, stimmen=stimmen,
                          anpassung_ordner=os.path.join(LAUFZEIT, "sprecher"), gefuehl=gefuehl,
                          lernstoff=_lernstoff_speichern)
    elif WORTFELD.erreichbar():
        strom = HoerStrom(schnell=lambda a, r: WORTFELD(a, r), melden=melden)
    else:
        return None
    for k in [k for k, v in LIVE.items() if time.monotonic() - v["start"] > 1800]:
        LIVE.pop(k, None)
    LIVE[kennung] = {"strom": strom, "meldungen": meldungen, "gelesen": 0, "ton": [], "start": t0, "id": kennung}
    if os.environ.get("TRUE_HEARING_NACHBAU", "an") != "aus" and os.path.exists(os.path.join(NACHBAU_ORDNER, "hoerrinde.pt")):
        try:
            LIVE[kennung]["nachbau"] = NachbauBegleiter(LIVE[kennung])
        except Exception as ex:
            print("Nachbau der Hörrinde nicht gestartet:", repr(ex), flush=True)
    return kennung


def live_neu(e):
    neu = e["meldungen"][e["gelesen"]:]
    e["gelesen"] += len(neu)
    _protokoll(e, neu)
    return neu


def _protokoll(e, neu):
    """Hörprotokoll auf dem eigenen Rechner (laufzeit/hoerprotokoll-JJJJMMTT.jsonl), um Fehler im Livebetrieb
    nachvollziehen zu können. Ohne Wortmeldungen und Zwischenstände, nur die Ereignisse; abschaltbar mit
    TRUE_HEARING_PROTOKOLL=aus."""
    if not neu or os.environ.get("TRUE_HEARING_PROTOKOLL", "") == "aus":
        return
    weg = {"wort", "teil"}
    try:
        with open(os.path.join(LAUFZEIT, time.strftime("hoerprotokoll-%Y%m%d.jsonl")), "a", encoding="utf-8") as f:
            for m in neu:
                if m.get("art") not in weg:
                    f.write(json.dumps(dict(_json(m), uhr=time.strftime("%H:%M:%S"), sitzung=e.get("id", "")[:6]),
                                       ensure_ascii=False) + "\n")
    except (OSError, TypeError, ValueError):
        pass
SPERRE = threading.Lock()


def dekodieren(roh, rate=16000):
    p = subprocess.run(["ffmpeg", "-v", "quiet", "-i", "pipe:0", "-ac", "1", "-ar", str(rate), "-f", "s16le", "pipe:1"],
                       input=roh, stdout=subprocess.PIPE, timeout=60)
    return np.frombuffer(p.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def _json(x):
    if isinstance(x, dict):
        return {str(k): _json(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_json(v) for v in x]
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, (np.floating, np.integer)):
        return x.item()
    return x


class Anfrage(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _senden(self, code, daten, art="application/json; charset=utf-8"):
        b = daten if isinstance(daten, bytes) else json.dumps(_json(daten), ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", art)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _formen(self, q, e):
        """Kleinhirn-Stufe: vertontes Stück (pcm16 16 kHz) nachformen -> pcm16, Endzustand in Kopfzeilen.
        Mit Sitzung e (POST /live/<id>/formen) ist sie ein Glied der Kette wie beim Menschen: den Zustand des vorigen
        Stücks (Lage, Lautstärke, Tonhöhe am Ende) hält das Ohr selbst, und das geformte Stück ist zugleich die
        Efferenzkopie fürs Ohr (wie /eigenton), damit Animas Echo nicht als Dazwischenreden zählt."""
        from . import kleinhirn
        zahl = lambda k, d=None: float(q[k][0]) if k in q and q[k][0] not in ("", "null", "None") else d
        n = int(self.headers.get("Content-Length", 0))
        roh = self.rfile.read(n) if n else b""
        ton = np.frombuffer(roh[: len(roh) // 2 * 2], dtype=np.int16).astype(np.float32) / 32768.0
        von = (zahl("lage_von", 0.0), zahl("spann_von", 1.0))
        bis = (zahl("lage_bis", von[0]), zahl("spann_bis", von[1]))
        an = (zahl("f0_an"), zahl("db_an"), zahl("f0_mitte"), zahl("db_mitte")) if "f0_an" in q or "db_an" in q else None
        if "plan" in q and q["plan"][0]:
            an = json.loads(q["plan"][0])      # Sprechplan aus der Kopfzeile X-Plan des vorigen Stücks
        if e is not None and an is None:
            kh = e.get("kh")
            # gleicher Redebeitrag von Anima: an das vorige Stück anschließen; nach einer Pause neu ansetzen
            if kh and time.monotonic() - kh["zeit"] < float(q.get("neu_nach_s", ["2.5"])[0]) + kh["dauer"]:
                an = kh["zustand"]
        if len(ton) > 16000 * 0.5:
            ton = kleinhirn.pausen_kuerzen(kleinhirn.stille_kuerzen(ton, 16000), 16000)
        aus, info = kleinhirn.formen(ton, 16000, (q.get("text") or [""])[0], (q.get("fokus") or [None])[0],
                                     von, bis, an, zahl("staerke", 1.0))
        if e is not None:
            e["kh"] = {"zustand": {k: v for k, v in info.items() if k not in ("fokus_s", "kerne")},
                       "zeit": time.monotonic(), "dauer": len(aus) / 16000}
            if q.get("eigenton", ["1"])[0] != "0":
                e["strom"].eigenton(aus, zahl("ab_s", 0.0))
        b = (np.clip(aus, -1, 1) * 32767).astype(np.int16).tobytes()
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(len(b)))
        for k in ("ende_f0", "ende_db", "mitte_f0", "mitte_db"):
            self.send_header("X-" + k.replace("_", "-").title(), str(info.get(k)))
        self.send_header("X-Fokus-S", json.dumps(info["fokus_s"]))
        self.send_header("X-Plan", json.dumps({k: v for k, v in info.items() if k not in ("fokus_s", "kerne")}))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(SEITE, "rb") as f:
                return self._senden(200, f.read(), "text/html; charset=utf-8")
        if self.path == "/stand":
            return self._senden(200, {"laeuft": True, "wortfeld": WORTFELD.erreichbar(), "wortfeld_url": WORTFELD.url,
                                      "lieder": len(MUSIK.lieder), "stimmabdruck": ABDRUCK.verfuegbar(),
                                      "stimmen": STIMMEN.namen()})
        if self.path == "/lieder":
            return self._senden(200, [{"name": n, "herkunft": l.get("herkunft"), "toene": len(l["schritte"]) + 1}
                                      for n, l in sorted(MUSIK.lieder.items())])
        self._senden(404, {"fehler": "unbekannt"})

    def do_POST(self):
        url = urlparse(self.path)
        if url.path == "/stimme/anlernen":
            # Stimme einer Person lernen (etwa 30 s Sprechen). Rohes 16-bit-PCM mit X-Format: pcm16, sonst jede Tondatei
            name = (parse_qs(url.query).get("name") or [""])[0].strip()
            n = int(self.headers.get("Content-Length", 0))
            roh = self.rfile.read(n) if n else b""
            if not name or not roh:
                return self._senden(400, {"fehler": "name und Ton nötig"})
            if self.headers.get("X-Format", "") == "pcm16":
                ton = np.frombuffer(roh, dtype=np.int16).astype(np.float32) / 32768.0
            else:
                ton = dekodieren(roh)
            if not ABDRUCK.verfuegbar():
                return self._senden(503, {"fehler": "Stimmabdruck-Modell fehlt"})
            stuecke = [ton[i:i + 16000 * 4] for i in range(0, max(1, len(ton) - 16000), 16000 * 4)]
            n_gut = sum(STIMMEN.anlernen(name, ABDRUCK(x)) for x in stuecke if len(x) >= 16000)
            return self._senden(200, {"name": name, "stuecke": n_gut, "stimmen": STIMMEN.namen()})
        if url.path == "/formen":
            return self._formen(parse_qs(url.query), None)
        if url.path == "/live/start":
            k = live_start((parse_qs(url.query).get("sprecher") or [None])[0])
            if not k:
                return self._senden(503, {"fehler": "Kein Wortfeld erreichbar (Spracherkennung läuft nicht)."})
            return self._senden(200, {"id": k, "fortlaufend": bool(STROM_FABRIK)})
        if url.path.startswith("/live/"):
            teile = url.path.split("/")
            e = LIVE.get(teile[2]) if len(teile) > 2 else None
            if not e:
                return self._senden(404, {"fehler": "unbekannte Sitzung"})
            n = int(self.headers.get("Content-Length", 0))
            if len(teile) > 3 and teile[3] == "das_war":
                # "Das war ich": den letzten Redebeitrag dieser Person zuordnen und ihre Stimme dazulernen
                name = (parse_qs(url.query).get("name") or [""])[0].strip()
                ton = np.concatenate(e["ton"])[-16000 * 10:] if e["ton"] else np.zeros(0, np.float32)
                ok = bool(name) and ABDRUCK.verfuegbar() and STIMMEN.anlernen(name, ABDRUCK(ton))
                return self._senden(200 if ok else 400, {"gelernt": bool(ok), "stimmen": STIMMEN.namen()})
            if len(teile) > 3 and teile[3] == "berichtigt":
                # "falsch verstanden" mit verbessertem Text: Fehlhörungen dieser Person sofort lernen
                try:
                    d = json.loads(self.rfile.read(n) or b"{}")
                    gehoert, richtig = str(d["gehoert"]), str(d["richtig"])
                except (ValueError, KeyError, TypeError, AttributeError):
                    return self._senden(400, {"fehler": "JSON {\"gehoert\": .., \"richtig\": .., \"name\": optional}"})
                name, u = e["strom"].berichtigt(gehoert, richtig, (d.get("name") or None))
                if u and e["ton"]:
                    # Ton + richtiger Text aufheben: Stoff, um die Spracherkennung später an seine Stimme anzupassen
                    ordner = os.path.join(LAUFZEIT, "sprecher", "berichtigt", name or "unbekannt")
                    os.makedirs(ordner, exist_ok=True)
                    stempel = time.strftime("%Y%m%d-%H%M%S")
                    ton = np.concatenate(e["ton"])[-16000 * 15:]
                    import wave
                    with wave.open(os.path.join(ordner, stempel + ".wav"), "wb") as w:
                        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
                        w.writeframes((np.clip(ton, -1, 1) * 32767).astype(np.int16).tobytes())
                    with open(os.path.join(ordner, stempel + ".txt"), "w", encoding="utf-8") as f:
                        json.dump({"gehoert": gehoert, "richtig": richtig}, f, ensure_ascii=False)
                _protokoll(e, [{"art": "_berichtigt", "name": name, "gelernt": u}])
                return self._senden(200, {"name": name, "gelernt": u})
            if len(teile) > 3 and teile[3] == "spricht":
                try:
                    d = json.loads(self.rfile.read(n) or b"{}")
                    an, text = bool(d.get("an")), d.get("text")
                except (ValueError, AttributeError):
                    return self._senden(400, {"fehler": "JSON {\"an\": true|false} erwartet"})
                e["strom"].selbst_spricht(an, text if isinstance(text, str) else None)
                _protokoll(e, [{"art": "_spricht", "an": an, "text": (text or "")[:80] if isinstance(text, str) else ""}])
                return self._senden(200, {"meldungen": live_neu(e)})
            if len(teile) > 3 and teile[3] == "formen":
                return self._formen(parse_qs(url.query), e)
            if len(teile) > 3 and teile[3] == "eigenton":
                try:
                    ab = float((parse_qs(url.query).get("ab_s") or ["0"])[0])
                except ValueError:
                    ab = 0.0
                roh = self.rfile.read(n) if n else b""
                ton = np.frombuffer(roh[: len(roh) // 2 * 2], dtype=np.int16).astype(np.float32) / 32768.0
                e["strom"].eigenton(ton, ab)
                _protokoll(e, [{"art": "_eigenton", "t": round(e["strom"].zeit_s, 3), "ab_s": round(ab, 3),
                                "dauer_s": round(len(ton) / 16000, 3)}])
                return self._senden(200, {"meldungen": live_neu(e)})
            if len(teile) > 3 and teile[3] == "erwartet":
                # Vorhersage von oben (Sprachzentren): {"woerter": {"wort": wahrscheinlichkeit, ...}}
                try:
                    w = json.loads(self.rfile.read(n) or b"{}").get("woerter") or {}
                except (ValueError, AttributeError):
                    return self._senden(400, {"fehler": "JSON {\"woerter\": {\"wort\": 0.3}} erwartet"})
                if e.get("nachbau"):
                    e["nachbau"].geben("erwartet", w)
                return self._senden(200, {"nachbau": bool(e.get("nachbau"))})
            if len(teile) > 3 and teile[3] == "blick":
                try:
                    e["strom"].blick_setzen(json.loads(self.rfile.read(n) or b"{}").get("auf_mich"))
                except (ValueError, AttributeError):
                    return self._senden(400, {"fehler": "JSON {\"auf_mich\": true|false|null} erwartet"})
                return self._senden(200, {"meldungen": live_neu(e)})
            if n:
                x = np.frombuffer(self.rfile.read(n), dtype=np.int16).astype(np.float32) / 32768.0
                e["ton"].append(x)
                e["strom"].hinein(x)
                if e.get("nachbau") and not e["strom"].selbst:
                    e["nachbau"].geben("ton", x)
            if len(teile) > 3 and teile[3] == "ende":
                e["strom"].schluss()
                time.sleep(0.3)
                ton = np.concatenate(e["ton"]) if e["ton"] else np.zeros(0, np.float32)
                enden = []
                for m in e["meldungen"]:
                    if m["art"] == "ende":
                        enden.append(m["text"])
                    elif m["art"] == "ende_ergaenzt" and enden:
                        enden[-1] = m["text"]
                text = " ".join(enden + list(e["strom"].phrasen)).strip() or None
                auswertung = None
                if ton.size >= 1600:
                    with SPERRE:
                        hw = Hoerweg(wortfeld=lambda a, r: text, musikgedaechtnis=MUSIK)
                        auswertung = hw(ton, 16000, mit_verlauf=True)
                        auswertung["rechts"].pop("klangfarbe", None)
                        LETZTE["form"], LETZTE["text"] = auswertung["rechts"].get("melodie_form"), text
                LIVE.pop(teile[2], None)
                return self._senden(200, {"meldungen": live_neu(e), "auswertung": auswertung})
            return self._senden(200, {"meldungen": live_neu(e)})
        if url.path == "/lernen":
            q = parse_qs(url.query)
            name = (q.get("name") or [""])[0].strip()[:80]
            if not name:
                return self._senden(400, {"fehler": "Name fehlt"})
            form = LETZTE["form"]
            if not form or len(form["schritte"]) < 3:
                return self._senden(400, {"fehler": "Die letzte Aufnahme hatte zu wenig Töne (mindestens 4 nötig)."})
            text = (q.get("text") or [""])[0].strip() or (LETZTE["text"] or "")
            with SPERRE:
                MUSIK.lernen(name, form, text)
            return self._senden(200, {"gemerkt": name, "toene": len(form["schritte"]) + 1, "lieder": len(MUSIK.lieder)})
        if url.path != "/hoeren":
            return self._senden(404, {"fehler": "unbekannt"})
        n = int(self.headers.get("Content-Length", 0))
        if n <= 0 or n > 50_000_000:
            return self._senden(400, {"fehler": "keine oder zu große Aufnahme"})
        audio = dekodieren(self.rfile.read(n))
        if audio.size < 1600:
            return self._senden(400, {"fehler": "Aufnahme zu kurz oder nicht lesbar"})
        with SPERRE:
            e = HW(audio, 16000, mit_verlauf=True)
            LETZTE["form"], LETZTE["text"] = e["rechts"].get("melodie_form"), e["links"].get("text")
        e["rechts"].pop("klangfarbe", None)
        self._senden(200, e)


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Anfrage)
    print(f"True Hearing Testseite: http://127.0.0.1:{PORT}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
