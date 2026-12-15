"""Testseite und Dienst: http://127.0.0.1:8794
  GET  /            Testseite (Aufnehmen-Knopf, links WAS, rechts WIE)
  POST /hoeren      Aufnahme (webm/ogg/wav, beliebige Rate) -> Ergebnis als JSON
  GET  /stand       läuft der Dienst, ist das Wortfeld erreichbar
Start: python3 -m true_hearing.dienst   (Port über TRUE_HEARING_PORT)"""
import json, os, subprocess, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

from .hoerweg import Hoerweg
from .wortfeld import Wortfeld

PORT = int(os.environ.get("TRUE_HEARING_PORT", "8794"))
SEITE = os.path.join(os.path.dirname(__file__), "seite.html")
WORTFELD = Wortfeld()
HW = Hoerweg(wortfeld=lambda a, r: WORTFELD(a, r) if WORTFELD.erreichbar() else None)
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
            return self._senden(200, {"laeuft": True, "wortfeld": WORTFELD.erreichbar(), "wortfeld_url": WORTFELD.url})
        self._senden(404, {"fehler": "unbekannt"})

    def do_POST(self):
        if self.path != "/hoeren":
            return self._senden(404, {"fehler": "unbekannt"})
        n = int(self.headers.get("Content-Length", 0))
        if n <= 0 or n > 50_000_000:
            return self._senden(400, {"fehler": "keine oder zu große Aufnahme"})
        audio = dekodieren(self.rfile.read(n))
        if audio.size < 1600:
            return self._senden(400, {"fehler": "Aufnahme zu kurz oder nicht lesbar"})
        with SPERRE:
            e = HW(audio, 16000, mit_verlauf=True)
        e["rechts"].pop("klangfarbe", None)
        self._senden(200, e)


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Anfrage)
    print(f"True Hearing Testseite: http://127.0.0.1:{PORT}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
