"""Wortfeld (links): Anschluss an einen Spracherkennungs-Dienst im OpenAI-Format (/v1/audio/transcriptions).
Das Wortfeld ist das eine Ersatzteil im Hörweg: Laute und Wörter lernt der Mensch über Jahre, hier übernimmt das ein
fertiges Modell. Es bekommt das volle Signal (Versuch: verschmierte Tonhöhe verwirrt Maschinen-Erkenner, Menschen nicht)."""
import io, json, os, urllib.request, uuid, wave

import numpy as np


def wav_bytes(audio, rate):
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
    return b.getvalue()


class Wortfeld:
    def __init__(self, url=None, sprache="de", zeitlimit=120.0):
        self.url = (url or os.environ.get("TRUE_HEARING_WORTFELD_URL", "http://127.0.0.1:8793")).rstrip("/")
        self.sprache = sprache
        self.zeitlimit = zeitlimit

    def erreichbar(self):
        for pfad in ("/health", "/v1/models"):
            try:
                with urllib.request.urlopen(self.url + pfad, timeout=1.5) as r:
                    if r.status == 200:
                        return True
            except Exception:
                pass
        return False

    def __call__(self, audio, rate):
        g = uuid.uuid4().hex
        teile = [f"--{g}\r\nContent-Disposition: form-data; name=\"language\"\r\n\r\n{self.sprache}\r\n".encode(),
                 f"--{g}\r\nContent-Disposition: form-data; name=\"model\"\r\n\r\nwortfeld\r\n".encode(),
                 (f"--{g}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"a.wav\"\r\nContent-Type: audio/wav\r\n\r\n").encode()
                 + wav_bytes(audio, rate) + b"\r\n", f"--{g}--\r\n".encode()]
        req = urllib.request.Request(self.url + "/v1/audio/transcriptions", data=b"".join(teile),
                                     headers={"Content-Type": f"multipart/form-data; boundary={g}"})
        with urllib.request.urlopen(req, timeout=self.zeitlimit) as r:
            return str(json.loads(r.read()).get("text", "")).strip()
