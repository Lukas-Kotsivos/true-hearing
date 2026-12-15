"""Wortfeld-Dienst: Spracherkennung auf dem Prozessor im OpenAI-Format.
  POST /v1/audio/transcriptions  (multipart: file, language)  -> {"text": ...}
  GET  /health
Modell über TRUE_HEARING_WORTFELD_MODELL (Standard CohereLabs/cohere-transcribe-2.0, Rückfall -nano).
Läuft nur auf dem Prozessor (Grafikkarte wird ausgeblendet). Port über TRUE_HEARING_WORTFELD_PORT (Standard 8793).
Braucht: torch (CPU), transformers>=5.27, soundfile."""
import email.parser, email.policy, io, json, os, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

os.environ.setdefault("HIP_VISIBLE_DEVICES", "")
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")

import numpy as np
import soundfile as sf
import torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor

MODELL = os.environ.get("TRUE_HEARING_WORTFELD_MODELL", "CohereLabs/cohere-transcribe-2.0")
PORT = int(os.environ.get("TRUE_HEARING_WORTFELD_PORT", "8793"))
FAEDEN = int(os.environ.get("TRUE_HEARING_WORTFELD_FAEDEN", "6"))
torch.set_num_threads(FAEDEN)
_typ = torch.bfloat16 if os.environ.get("TRUE_HEARING_WORTFELD_BF16", "1") == "1" else torch.float32
PROZ = AutoProcessor.from_pretrained(MODELL)
MOD = AutoModelForSpeechSeq2Seq.from_pretrained(MODELL, torch_dtype=_typ).eval()
SPERRE = threading.Lock()


def erkennen(audio, sprache="de"):
    with SPERRE, torch.inference_mode():
        e = PROZ.apply_transcription_request(audio, language=sprache)
        e = e.to(MOD.device, dtype=MOD.dtype)
        aus = MOD.generate(**e)
        return PROZ.decode(aus, skip_special_tokens=True, audio_chunk_index=e["audio_chunk_index"])[0].strip()


def auf_16k(y, r):
    if y.ndim > 1:
        y = y.mean(1)
    if r != 16000:
        n = int(len(y) * 16000 / r)
        y = np.interp(np.linspace(0, len(y) - 1, n), np.arange(len(y)), y)
    return y.astype(np.float32)


class Anfrage(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, code, d):
        b = json.dumps(d, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path in ("/health", "/v1/models"):
            return self._json(200, {"ok": True, "modell": MODELL})
        self._json(404, {"fehler": "unbekannt"})

    def do_POST(self):
        if not self.path.startswith("/v1/audio/transcriptions"):
            return self._json(404, {"fehler": "unbekannt"})
        roh = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        kopf = f"Content-Type: {self.headers.get('Content-Type')}\r\n\r\n".encode()
        nachricht = email.parser.BytesParser(policy=email.policy.default).parsebytes(kopf + roh)
        datei, sprache = None, "de"
        for teil in nachricht.iter_parts():
            name = teil.get_param("name", header="content-disposition")
            if name == "file":
                datei = teil.get_payload(decode=True)
            elif name == "language":
                sprache = teil.get_content().strip() or "de"
        if not datei:
            return self._json(400, {"fehler": "keine Datei"})
        y, r = sf.read(io.BytesIO(datei), dtype="float32")
        t0 = time.time()
        text = erkennen(auf_16k(y, r), sprache)
        self._json(200, {"text": text, "sekunden": round(time.time() - t0, 2)})


if __name__ == "__main__":
    erkennen(np.zeros(16000, np.float32))          # einmal warmlaufen
    print(f"Wortfeld bereit: {MODELL} auf Port {PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Anfrage).serve_forever()
