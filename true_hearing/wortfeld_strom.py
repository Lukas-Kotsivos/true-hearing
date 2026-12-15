"""Fortlaufendes Wortfeld: Spracherkennung, die beim Sprechen mitläuft (Nemotron 3.5 ASR Streaming, Deutsch).

Anders als eine Satz-Spracherkennung hört dieses Modell Stück für Stück zu und merkt sich, was es schon gehört
hat (Zwischenspeicher je Schicht). Neuer Ton wird nur einmal gerechnet; Wörter kommen heraus, sobald genug
gehört ist (Vorausschau 0,32 s, 0,56 s oder 1,12 s: vorausschau 3, 6 oder 13). Das entspricht dem Gehirn besser als das wiederholte
Erkennen des ganzen Satzes: dort wird jeder Laut auch nur einmal verarbeitet und laufend weitergereicht.

Läuft auf dem Prozessor (Grafikkarte ausgeblendet). Braucht torch (CPU) und transformers>=5.13.
    s = WortStrom(melden=print)          # Meldungen: {"art": "text", "text": "...", "gehoert_bis_s": ..}
    s.hinein(stueck_16k_float32); ...; s.schluss()
"""
import os
import queue
import threading
import time

os.environ.setdefault("HIP_VISIBLE_DEVICES", "")
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
os.environ.setdefault("OMP_WAIT_POLICY", "PASSIVE")   # wartende Fäden schlafen statt zu kreisen

import numpy as np

MODELL = os.environ.get("TRUE_HEARING_STROM_MODELL", "nvidia/nemotron-3.5-asr-streaming-0.6b")
_GELADEN = {}
RECHNEN = threading.Lock()      # ein Modell, eine Erkennung zur Zeit (generate ist nicht mehrfach gleichzeitig nutzbar)


def laden(modell=MODELL, faeden=None):
    if modell not in _GELADEN:
        import torch
        from transformers import AutoModelForRNNT, AutoProcessor
        # 3 Fäden: gemessen 1 Kern Last und 0,5 s Rückstand; 6 Fäden kämpften mit anderen Programmen (3,8 s Rückstand)
        torch.set_num_threads(int(faeden or os.environ.get("TRUE_HEARING_STROM_FAEDEN", "3")))
        proz = AutoProcessor.from_pretrained(modell)
        mod = AutoModelForRNNT.from_pretrained(modell, dtype=torch.float32).eval()
        _GELADEN[modell] = (proz, mod)
        w = WortStrom(modell=modell)                      # aufwärmen: der erste Durchlauf ist sonst langsam
        w.hinein(np.zeros(16000, np.float32))
        w.schluss()
    return _GELADEN[modell]


class WortStrom:
    def __init__(self, melden=None, sprache="de-DE", vorausschau=6, modell=MODELL, uhr=time.monotonic):
        from transformers import TextIteratorStreamer
        self.proz, self.mod = laden(modell)
        self.proz.set_num_lookahead_tokens(vorausschau)
        self.verzoegerung_ms = self.proz.streaming_latency_ms
        self.sprache = sprache
        self.melden = melden or (lambda m: None)
        self.uhr = uhr
        self.ton = np.zeros(0, np.float32)
        self.neu = threading.Condition()
        self.fertig = False
        self.text = ""
        self.gehoert_bis = 0.0
        self.rueckstand_max = 0.0              # wie weit das Erkennen hinter dem Gehörten lag (s)
        self.streamer = TextIteratorStreamer(self.proz.tokenizer, skip_special_tokens=True)
        self._erzeuger = threading.Thread(target=self._erzeugen, daemon=True)
        self._leser = threading.Thread(target=self._lesen, daemon=True)
        self._gestartet = False

    def hinein(self, stueck):
        with self.neu:
            self.ton = np.concatenate([self.ton, np.asarray(stueck, np.float32).ravel()])
            self.neu.notify_all()
        if not self._gestartet and len(self.ton) >= self.proz.num_samples_first_audio_chunk:
            self._gestartet = True
            self._erzeuger.start()
            self._leser.start()

    def schluss(self, warten_s=10.0):
        stille = np.zeros(int(self.verzoegerung_ms / 1000 * 16000) + 16000 // 2, np.float32)
        self.hinein(stille)                                   # Vorausschau auffüllen, damit das letzte Wort kommt
        with self.neu:
            self.fertig = True
            self.neu.notify_all()
        if self._gestartet:
            self._erzeuger.join(warten_s)
            self._leser.join(warten_s)
        return self.text.strip()

    def _warte_bis(self, n):
        with self.neu:
            while len(self.ton) < n and not self.fertig:
                self.neu.wait(0.5)
            return len(self.ton) >= n

    def _stuecke(self, erste):
        p = self.proz
        yield erste.input_features[:, : p.num_mel_frames_first_audio_chunk, :]
        idx = p.num_mel_frames_first_audio_chunk
        hop, nfft = p.feature_extractor.hop_length, p.feature_extractor.n_fft
        start = idx * hop - nfft // 2
        while True:
            ende = start + p.num_samples_per_audio_chunk
            if not self._warte_bis(ende):
                return
            e = p(self.ton[start:ende], sampling_rate=16000, is_streaming=True, is_first_audio_chunk=False,
                  language=self.sprache, return_tensors="pt")
            self.gehoert_bis = ende / 16000
            self.rueckstand_max = max(self.rueckstand_max, len(self.ton) / 16000 - self.gehoert_bis)
            yield e.input_features
            idx += p.num_mel_frames_per_audio_chunk
            start = idx * hop - nfft // 2

    def _erzeugen(self):
        import torch
        p = self.proz
        erste = p(self.ton[: p.num_samples_first_audio_chunk], sampling_rate=16000, is_streaming=True,
                  is_first_audio_chunk=True, language=self.sprache, return_tensors="pt")
        self.gehoert_bis = p.num_samples_first_audio_chunk / 16000
        with RECHNEN, torch.inference_mode():
            self.mod.generate(**{**erste, "input_features": self._stuecke(erste), "streamer": self.streamer})

    def _lesen(self):
        for stueck in self.streamer:
            if not stueck:
                continue
            self.text += stueck
            self.melden({"art": "text", "neu": stueck, "text": self.text.strip(), "roh": self.text, "gehoert_bis_s": round(self.gehoert_bis, 3),
                         "zeit": self.uhr()})
