"""Ohr bis Hirnstamm auf dem Prozessor: Schnecke (64 Gammaton-Kanäle), Haarzellen, Lautstärke-Regelung,
Takt-Ankopplung (Theta-Schwinger rastet auf Silbentakt ein). Messung Rechenzeit und Einrasten."""
import time, json, numpy as np, scipy.signal as ss, librosa
SR = 16000
def erb_freqs(n=64, lo=80, hi=7600):
    e = np.linspace(21.4*np.log10(1+0.00437*lo), 21.4*np.log10(1+0.00437*hi), n); return (10**(e/21.4)-1)/0.00437
FILTER = [ss.gammatone(f, "iir", fs=SR) for f in erb_freqs()]
LP = ss.butter(2, 1000, fs=SR, output="sos")
def schnecke(y):
    kan = np.stack([ss.lfilter(b, a, y) for b, a in FILTER])           # Basilarmembran-Orte
    hz = np.maximum(kan, 0) ** 0.3                                     # innere Haarzelle: Gleichrichten + Stauchen
    hz = ss.sosfilt(LP, hz, axis=1)                                    # Phasenkopplung bis ~1 kHz
    pegel = ss.lfilter([0.002], [1, -0.998], hz.mean(0))               # langsame Regelung (äußere Haarzellen/Reflex)
    return hz / (0.2 + pegel)
def huelle(n, rate=200):
    h = ss.resample_poly(n.mean(0), 1, SR//rate); return h
def theta(h, rate=200, f0=5.0):
    """Schwinger 4-8 Hz, wird von Einsätzen (Anstieg der Hülle) angestoßen und passt seine Frequenz an."""
    d = np.maximum(np.diff(h, prepend=h[0]), 0); d = d/(d.max()+1e-9)
    ph, f, phs = 0.0, f0, []
    for x in d:
        fehler = -np.sin(ph)                                            # Ziel: Einsatz bei Phase 0
        ph += 2*np.pi*f/rate + 0.6*x*fehler; f = np.clip(f + 0.05*x*fehler*rate/(2*np.pi), 3.5, 8.5)
        ph %= 2*np.pi; phs.append(ph)
    return np.array(phs), f
erg = {}
y = (np.random.randn(SR*5)*0.05).astype(np.float32); t0 = time.time(); n = schnecke(y)
erg["schnecke_ms_je_sekunde_audio_1kern"] = round((time.time()-t0)/5*1000, 1)
for rate in (3.0, 4.5, 6.0, 7.5):
    t = np.arange(SR*6)/SR; ein = (np.sin(2*np.pi*rate*t + 0.3*np.sin(2*np.pi*0.4*t)) > 0.3).astype(float)  # leicht schwankender Silbentakt
    y = (np.random.randn(len(t))*ein*0.1).astype(np.float32)
    h = huelle(schnecke(y)); phs, f = theta(h)
    d = np.maximum(np.diff(h, prepend=h[0]), 0); idx = np.where(d > 0.5*d.max())[0]; idx = idx[idx > 400]
    plv = float(np.abs(np.mean(np.exp(1j*phs[idx])))) if len(idx) else 0.0
    erg[f"silbentakt_{rate}Hz"] = {"eingerastet_PLV": round(plv, 2), "gelernte_frequenz": round(float(f), 2)}
print(json.dumps(erg, indent=1)); json.dump(erg, open("ergebnis_schnecke_takt.json", "w"), indent=1)
