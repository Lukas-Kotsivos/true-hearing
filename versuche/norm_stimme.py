"""Versuch: Stimmen erkennen wie das Gehirn, mit innerer Durchschnittsstimme ("Norm")?

Gehirn: Die Stimmfelder (oberer Schläfenlappen, rechts betont) kodieren eine Stimme als Abstand zu einer
gelernten Durchschnittsstimme; je weiter weg, desto stärker die Antwort und desto leichter erkennbar
(Latinus, McAleer, Bestelmeyer und Belin 2013).
Frage: Wird die Erkennung besser, wenn man jeden Stimmabdruck um die Durchschnittsstimme verschiebt?

Daten: EmoDB (10 Sprecher, 535 Sätze, 7 Gefühle). Anlernen mit 3 neutralen Sätzen je Person, geprüft an allen
anderen Sätzen, auch wütend, traurig, ängstlich (die Stimme klingt dann anders, wie bei Erkältung oder Aufregung).
Norm aus den jeweils ANDEREN 5 Sprechern (zwei Hälften, über Kreuz), damit sie nichts über die Geprüften weiß.
Aufruf: python versuche/norm_stimme.py ORDNER_MIT_EMODB_WAV MODELL.onnx
"""
import glob
import os
import sys

import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from true_hearing.stimmen import Abdruck  # noqa: E402


def gleichfehler(ziel, fremd):
    """Gleichfehlerrate: Schwelle, bei der gleich viele Fremde durchkommen wie Bekannte abgewiesen werden."""
    stufen = np.sort(np.concatenate([ziel, fremd]))
    fa = np.array([np.mean(fremd >= t) for t in stufen])
    fr = np.array([np.mean(ziel < t) for t in stufen])
    i = int(np.argmin(np.abs(fa - fr)))
    return float(fa[i] + fr[i]) / 2, float(stufen[i])


def bei_fremd(ziel, fremd, rate=0.01):
    t = float(np.quantile(fremd, 1 - rate))
    return t, float(np.mean(ziel >= t))


def main():
    ordner, modell = sys.argv[1], sys.argv[2]
    ab = Abdruck(modell)
    dateien = sorted(glob.glob(os.path.join(ordner, "*.wav")))
    v, wer, gefuehl, neutral = [], [], [], []
    for d in dateien:
        y, r = sf.read(d, dtype="float32")
        if r != 16000:
            import scipy.signal as ss
            y = ss.resample_poly(y, 16000, r).astype(np.float32)
        e = ab(y, 16000)
        if e is None:
            continue
        n = os.path.basename(d)
        v.append(e)
        wer.append(n[:2])
        gefuehl.append(n[5])
        neutral.append(n[5] == "N")
    v, wer, gefuehl, neutral = np.array(v), np.array(wer), np.array(gefuehl), np.array(neutral)
    sprecher = sorted(set(wer))
    print(f"{len(v)} Sätze, {len(sprecher)} Sprecher")
    haelften = [sprecher[0::2], sprecher[1::2]]
    erg = {"roh": ([], []), "norm": ([], [])}
    markant, treffer = [], []
    for k in range(2):
        pruef, andere = haelften[k], haelften[1 - k]
        norm = v[np.isin(wer, andere)].mean(0)
        for art in ("roh", "norm"):
            zen = (lambda x: x) if art == "roh" else (lambda x: x - norm)
            einh = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True)
            vorbild = {}
            anlern = set()
            for s in pruef:
                idx = np.where((wer == s) & neutral)[0][:3]
                anlern |= set(idx.tolist())
                vorbild[s] = einh(zen(v[idx]).mean(0))
            for i in np.where(np.isin(wer, pruef))[0]:
                if i in anlern:
                    continue
                x = einh(zen(v[i]))
                for s in pruef:
                    (erg[art][0] if s == wer[i] else erg[art][1]).append(float(vorbild[s] @ x))
                if art == "norm":
                    markant.append(float(np.linalg.norm(v[i] - norm)))
                    best = max(pruef, key=lambda s: float(vorbild[s] @ x))
                    treffer.append(best == wer[i])
    for art, (z, f) in erg.items():
        z, f = np.array(z), np.array(f)
        g, t = gleichfehler(z, f)
        t1, quote = bei_fremd(z, f)
        print(f"{art:5s} gleiche Person {np.median(z):.2f} (10-90 %: {np.quantile(z, .1):.2f}-{np.quantile(z, .9):.2f}) | "
              f"andere {np.median(f):.2f} ({np.quantile(f, .1):.2f}-{np.quantile(f, .9):.2f}) | "
              f"Gleichfehler {g * 100:.1f} % bei {t:.2f} | bei 1 % Verwechslung Schwelle {t1:.2f}, erkannt {quote * 100:.0f} %")
    m, tr = np.array(markant), np.array(treffer)
    grenze = np.median(m)
    print(f"Markante Stimmen (weit weg von der Norm) richtig: {tr[m >= grenze].mean() * 100:.1f} %, "
          f"unauffällige: {tr[m < grenze].mean() * 100:.1f} %")


if __name__ == "__main__":
    main()
