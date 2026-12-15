"""Gefühl in der Stimme des anderen: froh oder bedrückt (Valenz), wach oder ruhig (Erregung), bestimmt oder zaghaft.

Im Gehirn: Die rechte Hörrinde und die Furche im Schläfenlappen werten den Tonfall aus; der Mandelkern bewertet
ihn (Schirmer und Kotz 2006). Erregung hört man leicht (laut, hoch, schnell); ob jemand froh oder traurig ist, steckt
in feineren Dingen wie Klangfarbe, Spannung der Stimme und kleinen Tonhöhenbewegungen (Banse und Scherer 1996),
und der Mensch nimmt dafür auch die Worte dazu.

Nachbau: ein vortrainiertes Modell für Gefühlsdimensionen (audEERING wav2vec2, auf dem MSP-Podcast trainiert,
Lizenz CC BY-NC-SA 4.0, also nichtkommerziell wie dieses Projekt). Es liefert Erregung, Bestimmtheit und Valenz
von 0 bis 1. Läuft auf dem Prozessor, nur nach einem Redebeitrag (nicht im Takt), etwa 0,3 bis 1 s.
Ehrlich: Valenz allein aus dem Ton ist auch beim Menschen unsicher; der Wert ist ein Hinweis, kein Urteil.
"""
import os
import threading
import time

import numpy as np

MODELL = os.environ.get("TRUE_HEARING_GEFUEHL_MODELL", "audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim")
_GELADEN = {}
_SPERRE = threading.Lock()


def _laden():
    if "m" in _GELADEN:
        return _GELADEN["m"]
    import torch
    import torch.nn as nn
    from transformers import Wav2Vec2FeatureExtractor
    from transformers.models.wav2vec2.modeling_wav2vec2 import Wav2Vec2Model, Wav2Vec2PreTrainedModel

    class Kopf(nn.Module):
        def __init__(self, config):
            super().__init__()
            self.dense = nn.Linear(config.hidden_size, config.hidden_size)
            self.dropout = nn.Dropout(config.final_dropout)
            self.out_proj = nn.Linear(config.hidden_size, config.num_labels)

        def forward(self, x):
            return self.out_proj(self.dropout(torch.tanh(self.dense(self.dropout(x)))))

    class GefuehlsModell(Wav2Vec2PreTrainedModel):
        def __init__(self, config):
            super().__init__(config)
            self.wav2vec2 = Wav2Vec2Model(config)
            self.classifier = Kopf(config)
            self.post_init()

        def forward(self, x):
            h = self.wav2vec2(x)[0].mean(dim=1)
            return self.classifier(h)

    torch.set_num_threads(int(os.environ.get("TRUE_HEARING_GEFUEHL_FAEDEN", "2")))
    proz = Wav2Vec2FeatureExtractor.from_pretrained(MODELL)
    modell = GefuehlsModell.from_pretrained(MODELL).eval()
    _GELADEN["m"] = (proz, modell, torch)
    return _GELADEN["m"]


def verfuegbar():
    try:
        import transformers  # noqa: F401
        import torch  # noqa: F401
        return True
    except ImportError:
        return False


def vorhanden():
    """Ist das Modell schon geladen worden (liegt im Hugging-Face-Zwischenspeicher)? Lädt nichts herunter."""
    if not verfuegbar():
        return False
    try:
        from huggingface_hub import try_to_load_from_cache
        return isinstance(try_to_load_from_cache(MODELL, "config.json"), str)
    except Exception:
        return False


HALTEN_S = float(os.environ.get("TRUE_HEARING_GEFUEHL_HALTEN_S", "90"))   # so lange nach dem letzten Satz geladen


def _freigabe_planen():
    """Modell (1,4 GB) wieder freigeben, wenn eine Weile niemand spricht; wird beim nächsten Satz neu geladen
    (ein paar Sekunden, die Meldung kommt ohnehin erst nach dem Redeende). 0 = immer geladen lassen."""
    if HALTEN_S <= 0 or _GELADEN.get("uhr"):
        return

    def pruefen():
        while True:
            time.sleep(min(30.0, HALTEN_S / 2))
            with _SPERRE:
                if "m" not in _GELADEN:
                    _GELADEN.pop("uhr", None)
                    return
                if time.monotonic() - _GELADEN.get("zuletzt", 0) >= HALTEN_S:
                    _GELADEN.pop("m", None)
                    _GELADEN.pop("uhr", None)
                    import gc
                    gc.collect()
                    return
    _GELADEN["uhr"] = threading.Thread(target=pruefen, daemon=True)
    _GELADEN["uhr"].start()


def bewerten(ton, rate=16000):
    """-> {"erregung", "bestimmtheit", "valenz"} je 0 bis 1 (0,5 = neutral), oder None ohne Modell."""
    if len(ton) < rate * 0.5 or not verfuegbar():
        return None
    with _SPERRE:
        proz, modell, torch = _laden()
        x = proz(np.asarray(ton, np.float32)[: rate * 20], sampling_rate=rate, return_tensors="pt").input_values
        with torch.no_grad():
            a, d, v = modell(x)[0].tolist()                       # Reihenfolge laut Modellkarte: arousal, dominance, valence
        _GELADEN["zuletzt"] = time.monotonic()
    _freigabe_planen()
    return {"erregung": round(float(a), 3), "bestimmtheit": round(float(d), 3), "valenz": round(float(v), 3)}
