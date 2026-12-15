"""Kleine Hilfen ohne scipy: Faltung über FFT, Glätten, Umrechnen."""
import numpy as np

RATE = 16000


def naechste_zweierpotenz(n):
    return 1 << int(np.ceil(np.log2(max(1, n))))


def falten(x, h):
    """Lineare Faltung von x (..., n) mit h (..., m) über FFT, Länge n (kausal, Ende abgeschnitten)."""
    n = x.shape[-1]
    m = h.shape[-1]
    N = naechste_zweierpotenz(n + m - 1)
    y = np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(h, N), N)[..., :n]
    return y.astype(np.float32)


def glaetten(x, zeit_s, rate):
    """Einpoliger Tiefpass entlang der letzten Achse (wie ein Kondensator), Zeitkonstante zeit_s."""
    a = float(np.exp(-1.0 / (zeit_s * rate)))
    h = (1 - a) * a ** np.arange(int(zeit_s * rate * 7) + 1, dtype=np.float32)
    return falten(x, h)


def verkleinern(x, faktor):
    """Abtastrate durch Mitteln über Blöcke senken (vorher mitteln wirkt als Tiefpass)."""
    n = (x.shape[-1] // faktor) * faktor
    return x[..., :n].reshape(*x.shape[:-1], n // faktor, faktor).mean(-1)


def db(x, boden=1e-10):
    return 10 * np.log10(np.maximum(x, boden))


def halbtoene(f, bezug=440.0):
    return 69 + 12 * np.log2(np.maximum(f, 1e-9) / bezug)
