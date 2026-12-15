"""Versuch: erkennt das Gefühlsmodell froh gegen traurig/ärgerlich in deutscher Sprache?

Grundlage: Berliner Datenbank emotionaler Sprache (EmoDB, TU Berlin 1999; 10 Sprecher, 10 Sätze, 7 Gefühle,
Schauspieler, also eher deutlich gespielt). Buchstabe 6 im Dateinamen: W Ärger, L Langeweile, E Ekel, A Angst,
F Freude, T Trauer, N neutral.
Aufruf: python3 versuche/valenz_pruefen.py ORDNER_MIT_WAVS
"""
import glob
import os
import sys
import time

import numpy as np
import soundfile as sf

sys.path.insert(0, ".")
from true_hearing.gefuehlston import bewerten  # noqa: E402

NAMEN = {"W": "Ärger", "L": "Langeweile", "E": "Ekel", "A": "Angst", "F": "Freude", "T": "Trauer", "N": "neutral"}

if __name__ == "__main__":
    dateien = sorted(glob.glob(os.path.join(sys.argv[1], "*.wav")))
    werte, zeiten = {}, []
    for p in dateien:
        y, r = sf.read(p, dtype="float32")
        if r != 16000:
            y = np.interp(np.linspace(0, len(y) - 1, int(len(y) * 16000 / r)), np.arange(len(y)), y).astype(np.float32)
        t = time.monotonic()
        b = bewerten(y)
        zeiten.append(time.monotonic() - t)
        werte.setdefault(os.path.basename(p)[5], []).append(b)
    print(f"{len(dateien)} Aufnahmen, Rechenzeit je Aufnahme {np.median(zeiten):.2f} s (Median)")
    print("Gefühl      Valenz  Erregung  Bestimmtheit  (Mittel)")
    for k in "FNLTAEW":
        if k in werte:
            v = np.array([[x["valenz"], x["erregung"], x["bestimmtheit"]] for x in werte[k]])
            print(f"{NAMEN[k]:11s} {v[:, 0].mean():.2f}    {v[:, 1].mean():.2f}      {v[:, 2].mean():.2f}   n={len(v)}")
    froh = [x["valenz"] for x in werte.get("F", [])]
    schlecht = [x["valenz"] for k in "TWEA" for x in werte.get(k, [])]
    if froh and schlecht:
        # Wahrscheinlichkeit, dass eine frohe Aufnahme höhere Valenz hat als eine unangenehme (AUC)
        auc = np.mean([[f > s for s in schlecht] for f in froh])
        print(f"Freude über Trauer/Ärger/Ekel/Angst gereiht: {auc:.2f} (0,5 = Raten, 1 = immer richtig)")
        trauer = [x["valenz"] for x in werte.get("T", [])]
        print(f"Freude über Trauer: {np.mean([[f > s for s in trauer] for f in froh]):.2f}")
