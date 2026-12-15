"""Versuch: Silben zählen (linke Hörrinde) gegen die Silbenzahl des gesprochenen Texts.
Aufruf: python silben_zaehlen.py ergebnis.json   (Datei mit {"sprache":[{"datei":..,"ref":..}]} und Ordnern)"""
import sys, re, json, glob, os
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from true_hearing import Hoerweg

def silben_im_text(t):
    return len(re.findall(r"(?:ie|ei|eu|au|äu|[aeiouäöüy])+", t.lower()))

def laden(p):
    y, r = sf.read(p, dtype="float32")
    if y.ndim > 1: y = y.mean(1)
    if r != 16000:
        n = int(len(y) * 16000 / r); y = np.interp(np.linspace(0, len(y) - 1, n), np.arange(len(y)), y).astype(np.float32)
    return y

if __name__ == "__main__":
    ref = json.load(open(sys.argv[1]))["sprache"]
    ordner = sys.argv[2:]
    hw = Hoerweg(); fehler = []
    for r in ref:
        pfad = next((p for o in ordner for p in glob.glob(os.path.join(o, "**", r["datei"]), recursive=True)), None)
        if not pfad: continue
        e = hw(laden(pfad)); n = len(e["links"]["silben"]); s = silben_im_text(r["ref"])
        fehler.append(abs(n - s) / s); print(f"{r['datei']:32s} gezählt {n:3d}  im Text {s:3d}  Tempo {e['links']['tempo_silben_s']}/s  Takt {e['links']['theta_hz']} Hz")
    print("mittlere Abweichung:", round(100 * float(np.mean(fehler)), 1), "%")
