"""Die gleiche Schnecke wie ohr/schnecke.py, gerechnet auf der Grafikkarte (nur für das Aufbereiten von Lernstoff).

Gleiche Rechnung (Faltung über FFT, einpoliger Tiefpass als Faltung, Regelung über Nachbarorte), nur mit torch.
Ergebnis wird beim Einrichten gegen die Prozessor-Fassung geprüft.
"""
import numpy as np

from ..ohr import Schnecke
from ..signal import RATE

_cache = {}


def _torch():
    import torch
    return torch


def _falten(x, h):
    torch = _torch()
    n, m = x.shape[-1], h.shape[-1]
    N = 1 << int(np.ceil(np.log2(n + m - 1)))
    return torch.fft.irfft(torch.fft.rfft(x, N) * torch.fft.rfft(h, N), N)[..., :n]


def _tiefpass(zeit_s, rate, dev):
    torch = _torch()
    a = float(np.exp(-1.0 / (zeit_s * rate)))
    return torch.from_numpy((1 - a) * a ** np.arange(int(zeit_s * rate * 7) + 1, dtype=np.float32)).to(dev)


def huellen_log_gpu(ton, dev="cuda", rate=RATE, takt=100):
    """Wie merkmale.huellen_log, auf der Grafikkarte: (64, Zeit) logarithmische Hüllen, 100 je Sekunde."""
    torch = _torch()
    if dev not in _cache:
        s = Schnecke(rate=rate)
        _cache[dev] = (s, torch.from_numpy(s.impulse).to(dev), _tiefpass(1 / (2 * np.pi * 1000), rate, dev),
                       _tiefpass(s.regel_zeit, rate, dev))
    s, imp, tp1, tp2 = _cache[dev]
    with torch.no_grad():
        y = torch.from_numpy(np.asarray(ton, np.float32)).to(dev)
        bm = _falten(y.expand(imp.shape[0], -1), imp)
        hz = torch.clamp(bm, min=0) ** s.stauchung
        hz = _falten(hz, tp1)
        pegel = _falten(hz, tp2)
        nachbarn = (torch.roll(pegel, 1, 0) + pegel + torch.roll(pegel, -1, 0)) / 3
        hz = hz / (0.05 + nachbarn)
        schritt = rate // takt
        n = hz.shape[1] // schritt
        huelle = hz[:, :n * schritt].reshape(hz.shape[0], n, schritt).mean(2)
        return torch.log(huelle + 1e-3).cpu().numpy()
