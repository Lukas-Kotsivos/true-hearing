"""Grundprinzip: ein einziges Fenster kann nicht zugleich zeitlich und tonhöhen-fein sein. Darum zwei Hälften."""
import json, numpy as np, librosa
SR = 16000; rng = np.random.default_rng(0)
def links(y):  return librosa.feature.melspectrogram(y=y, sr=SR, n_fft=400, hop_length=80, n_mels=24, power=2.0)   # 25 ms
def rechts(y): return np.abs(librosa.stft(y, n_fft=4096, hop_length=800))**2                                      # 256 ms
def luecke_erkannt(feat, g_ms):
    e = 10*np.log10(feat.sum(0)+1e-12); mitte = e[len(e)//4: 3*len(e)//4]
    return (np.median(e) - mitte.min()) > 3.0
erg = {"luecke": {}, "tonhoehe": {}}
for g in (2, 5, 10, 20, 40, 80):
    tl, tr = 0, 0
    for k in range(20):
        n = rng.standard_normal(int(SR*0.6)).astype(np.float32)*0.1
        a = len(n)//2 - int(SR*g/2000); n[a:a+int(SR*g/1000)] = 0
        tl += luecke_erkannt(links(n), g); tr += luecke_erkannt(rechts(n), g)
    erg["luecke"][f"{g} ms"] = {"links": tl/20, "rechts": tr/20}
def ton(f0, dur=0.3):
    t = np.arange(int(SR*dur))/SR; return sum(np.sin(2*np.pi*f0*h*t + rng.uniform(0, 6))/h for h in range(1, 7)).astype(np.float32)*0.2
def tonhoehe(spek, freqs):
    cand = 440*2**((np.arange(-24*8, 12*8)/8)/12)          # Achtel-Halbtöne 110..880 Hz
    s = spek.mean(1); sc = [sum(np.interp(c*h, freqs, s)/h for h in range(1, 6)) for c in cand]
    return cand[int(np.argmax(sc))]
fl = librosa.mel_frequencies(n_mels=24, fmin=0, fmax=SR/2); fr = np.fft.rfftfreq(4096, 1/SR)
for d in (0.25, 0.5, 1, 2):
    ok_l, ok_r = 0, 0
    for k in range(20):
        f = 200*2**(rng.uniform(0, 12)/12); f2 = f*2**(d/12)
        pl = [tonhoehe(links(ton(x)), fl) for x in (f, f2)]; pr = [tonhoehe(rechts(ton(x)), fr) for x in (f, f2)]
        ok_l += pl[1] > pl[0]; ok_r += pr[1] > pr[0]
    erg["tonhoehe"][f"{d} Halbtöne höher erkannt"] = {"links": ok_l/20, "rechts": ok_r/20}
print(json.dumps(erg, ensure_ascii=False, indent=1))
json.dump(erg, open("ergebnis_fenster.json", "w"), ensure_ascii=False, indent=1)
