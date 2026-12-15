"""Testseite und Dienst: http://127.0.0.1:8794
  GET  /            Testseite (Aufnehmen-Knopf, links WAS, rechts WIE)
  POST /hoeren      Aufnahme (webm/ogg/wav, beliebige Rate) -> Ergebnis als JSON
  GET  /stand       läuft der Dienst, ist das Wortfeld erreichbar
  POST /lernen?name=..&text=..   letzte Aufnahme als Lied merken (Melodie-Gedächtnis)
  GET  /lieder      bekannte Lieder
Start: python3 -m true_hearing.dienst   (Port über TRUE_HEARING_PORT)"""
import json, os, subprocess, threading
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

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(SEITE, "rb") as f:
                return self._senden(200, f.read(), "text/html; charset=utf-8")
        if self.path == "/stand":
            return self._senden(200, {"laeuft": True, "wortfeld": WORTFELD.erreichbar(), "wortfeld_url": WORTFELD.url,
                                      "lieder": len(MUSIK.lieder)})
        if self.path == "/lieder":
            return self._senden(200, [{"name": n, "herkunft": l.get("herkunft"), "toene": len(l["schritte"]) + 1}
                                      for n, l in sorted(MUSIK.lieder.items())])
        self._senden(404, {"fehler": "unbekannt"})

    def do_POST(self):
        url = urlparse(self.path)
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
