"""Aussprache einer Sprechstimme prüfen, wie die eigene Hörkontrolle beim Menschen (obere Schläfenwindung hört
die eigene Stimme mit): Die Spracherkennung hört jede Probe ab, und ein Vergleich mit dem Solltext zeigt, welche
Wörter falsch ankommen.

Ordner: WURZEL/<stimme>/NN.wav mit NN.txt (Solltext). Ausgabe je Stimme: Anteil falsch verstandener Wörter und
die Liste der Verwechslungen (gesagt -> verstanden).
Aufruf: python versuche/aussprache_pruefen.py WURZEL [WORTFELD_URL]
"""
import difflib
import glob
import os
import re
import sys

import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from true_hearing.wortfeld import Wortfeld  # noqa: E402


def woerter(t):
    return re.findall(r"[a-zäöüß0-9]+", (t or "").lower())


def main():
    wurzel = sys.argv[1]
    wf = Wortfeld(sys.argv[2] if len(sys.argv) > 2 else None)
    for stimme in sorted(d for d in os.listdir(wurzel) if os.path.isdir(os.path.join(wurzel, d))):
        fehler, gesamt, liste = 0, 0, []
        for wav in sorted(glob.glob(os.path.join(wurzel, stimme, "*.wav"))):
            txt = wav[:-4] + ".txt"
            if not os.path.exists(txt):
                continue
            y, r = sf.read(wav, dtype="float32")
            y = y if y.ndim == 1 else y.mean(1)
            if r != 16000:
                n = int(len(y) * 16000 / r)
                y = np.interp(np.linspace(0, len(y) - 1, n), np.arange(len(y)), y).astype(np.float32)
            soll = woerter(open(txt, encoding="utf-8").read())
            ist = woerter(wf(y, 16000) or "")
            gesamt += len(soll)
            for op, a0, a1, b0, b1 in difflib.SequenceMatcher(a=soll, b=ist, autojunk=False).get_opcodes():
                if op == "equal":
                    continue
                fehler += max(a1 - a0, b1 - b0)
                liste.append(f"{' '.join(soll[a0:a1]) or '-'} -> {' '.join(ist[b0:b1]) or '-'}")
        if gesamt:
            print(f"{stimme}: {fehler}/{gesamt} Wörter falsch verstanden ({100 * fehler / gesamt:.1f} %)")
            for x in liste[:25]:
                print("   ", x)


if __name__ == "__main__":
    main()
