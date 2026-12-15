"""Versuch: Hörrinde links/rechts nach Albouy/Zatorre 2020 und Poeppel (AST).
Spektrogramm auf Oktav-Achse -> 2D-Modulationsraum -> zwei Ströme:
  links  = zeitlich fein (alle Taktwechsel bis 50 Hz), aber Tonhöhe grob verschmiert
  rechts = Tonhöhe fein (bis ~9 Schwingungen je Oktave), aber zeitlich träge (< 4 Hz, ~250 ms)
Rücksynthese per Griffin-Lim, dann messen: Wörter (Spracherkennung), Tonhöhe (pyin), Rhythmus (Einsätze)."""
import numpy as np, librosa

SR = 16000; NFFT = 1024; HOP = 160; FR = SR / HOP
NB = 128; FMIN, FMAX = 80.0, 7600.0
OKT = np.log2(FMAX / FMIN); BPO = NB / OKT          # Bänder je Oktave
LOGF = FMIN * 2 ** (np.arange(NB) / BPO)
LINF = np.fft.rfftfreq(NFFT, 1 / SR)

def zu_okt(M):   # (freq_lin, t) -> (NB, t)
    return np.stack([np.interp(LOGF, LINF, M[:, t]) for t in range(M.shape[1])], 1)

def zu_lin(L):
    out = np.zeros((len(LINF), L.shape[1]))
    for t in range(L.shape[1]):
        out[:, t] = np.interp(LINF, LOGF, L[:, t], left=L[0, t] - 3, right=L[-1, t] - 3)
    return out

def filtern(L, zeit_max_hz=None, spek_max_cpo=None):
    """L: log-Spektrogramm (NB, T). Weicher Tiefpass im Modulationsraum."""
    T = L.shape[1]
    pad = np.pad(L, ((0, NB), (0, T)), mode="reflect")
    F = np.fft.fft2(pad)
    sm = np.abs(np.fft.fftfreq(pad.shape[0], 1 / BPO))[:, None]   # Schwingungen je Oktave
    tm = np.abs(np.fft.fftfreq(pad.shape[1], 1 / FR))[None, :]    # Hz
    g = np.ones_like(F, dtype=float)
    if zeit_max_hz: g = g * (1 / (1 + (tm / zeit_max_hz) ** 8))
    if spek_max_cpo: g = g * (1 / (1 + (sm / spek_max_cpo) ** 8))
    return np.real(np.fft.ifft2(F * g))[:NB, :T]

def strom(y, art, n_iter=48):
    S = np.abs(librosa.stft(y, n_fft=NFFT, hop_length=HOP))
    L = np.log(zu_okt(S) + 1e-5)
    if art == "links":   Lf = filtern(L, zeit_max_hz=None, spek_max_cpo=0.75)
    elif art == "rechts": Lf = filtern(L, zeit_max_hz=4.0, spek_max_cpo=None)
    else: Lf = L
    M = np.exp(zu_lin(Lf))
    M[LINF < FMIN * 0.9] *= 0.05
    y2 = librosa.griffinlim(M, n_iter=n_iter, hop_length=HOP, n_fft=NFFT, random_state=0)
    return y2 / (np.abs(y2).max() + 1e-9) * 0.7

def merkmale(y):
    """Was Anima wirklich bekäme (ohne Rücksynthese): links 25-ms-Fenster grob, rechts 200-ms-Fenster fein."""
    li = librosa.feature.melspectrogram(y=y, sr=SR, n_fft=400, hop_length=80, n_mels=24)       # 25 ms, 5 ms Schritt, 24 Bänder
    re = np.abs(librosa.stft(y, n_fft=4096, hop_length=800))                                      # 256 ms Fenster, 50 ms Schritt, 3,9 Hz Raster
    return li, re
