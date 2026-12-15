import sys, os, glob, json, re
import numpy as np, librosa, jiwer, sherpa_onnx
import modulationsraum as stm
OUT = ""
M = sys.argv[1] if len(sys.argv) > 1 else "sherpa-onnx-whisper-small/"
rec = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=M+"small-encoder.int8.onnx", decoder=M+"small-decoder.int8.onnx",
        tokens=M+"small-tokens.txt", language="de", task="transcribe", num_threads=4)
def asr(y):
    s = rec.create_stream(); s.accept_waveform(stm.SR, y.astype(np.float32)); rec.decode_stream(s); return s.result.text
def norm(t): return " ".join(re.sub(r"[^\wäöüß ]", " ", t.lower()).split())
def resyn(y, zeit=None, spek=None):
    S = np.abs(librosa.stft(y, n_fft=stm.NFFT, hop_length=stm.HOP)); L = np.log(stm.zu_okt(S) + 1e-5)
    Mg = np.exp(stm.zu_lin(stm.filtern(L, zeit_max_hz=zeit, spek_max_cpo=spek))); Mg[stm.LINF < 72] *= 0.05
    y2 = librosa.griffinlim(Mg, n_iter=32, hop_length=stm.HOP, n_fft=stm.NFFT, rng=np.random.default_rng(0)); return y2/(np.abs(y2).max()+1e-9)*0.7
clips = sorted(glob.glob(os.path.join(sys.argv[2] if len(sys.argv) > 2 else "proben", "*.wav")))
sprache = []
for p in clips:
    y, _ = librosa.load(p, sr=stm.SR); y = y[:stm.SR*12]; sprache.append((y, norm(asr(y))))
rng = np.random.default_rng(1); mel = []
for i in range(6):
    noten = 55 + rng.integers(0, 14, 8); dur = 0.3; t = np.arange(int(stm.SR*dur))/stm.SR; amp = rng.uniform(0.2, 1, 6)
    y = np.concatenate([sum(amp[h]*np.sin(2*np.pi*440*2**((n-69)/12)*(h+1)*t)/(h+1) for h in range(6))*np.minimum(1, np.minimum(t/0.02, (dur-t)/0.04)) for n in noten] + [np.zeros(1600)])
    mel.append((y.astype(np.float32)/np.abs(y).max()/1.4, noten))
def mel_score(y2, noten):
    f, v, _ = librosa.pyin(y2, fmin=120, fmax=1100, sr=stm.SR, frame_length=1024, hop_length=stm.HOP); f = np.where(v, f, np.nan); k = len(f)//8
    ok = 0
    for j, n in enumerate(noten):
        seg = f[j*k+k//4: j*k+3*k//4]
        if np.isfinite(seg).sum() > 2:
            h = 69 + 12*np.log2(np.nanmedian(seg)/440); ok += abs(h-n) < 0.5
    return ok/8
bed = [("voll", None, None)] + [(f"links_spek<{c}", None, c) for c in (2, 1, 0.5, 0.25)] + [(f"rechts_zeit<{c}Hz", c, None) for c in (8, 4, 2, 1)]
erg = {}
for name, z, s in bed:
    w = [jiwer.wer(r, norm(asr(resyn(y, z, s))) or "x") for y, r in sprache]
    m = [mel_score(resyn(y, z, s), n) for y, n in mel]
    erg[name] = {"wortfehler": round(float(np.mean(w)), 3), "woerter_verstanden": round(1-float(np.mean(np.minimum(w,1))), 3), "melodie_noten_richtig": round(float(np.mean(m)), 3)}
    print(name, erg[name], flush=True)
json.dump(erg, open(OUT+"ergebnis_doppeltrennung.json", "w"), ensure_ascii=False, indent=1)
