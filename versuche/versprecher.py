"""Versuch: Versprecher und Zögern in echten (vertonten) Sätzen. Was schreibt der Erkenner, was wird bereinigt?

Aufruf: python3 versuche/versprecher.py ORDNER [--strom]
"""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, ".")
import startsignal  # noqa: E402

if __name__ == "__main__":
    ordner = [a for a in sys.argv[1:] if not a.startswith("--")][0]
    strom = "--strom" in sys.argv
    for p in sorted(glob.glob(os.path.join(ordner, "*.wav"))):
        m, _ = startsignal.lauf(p, strom=strom, echtzeit=strom)
        z = [e for e in m if e["art"] == "zoegern"]
        h = [e for e in m if e["art"] == "halten"]
        enden = [e for e in m if e["art"] in ("ende", "ende_ergaenzt")]
        e = enden[-1] if enden else {}
        print(os.path.basename(p), "| Zögern", [x["dauer_s"] for x in z], "| halten", [x["gruende"] for x in h])
        print("   wörtlich :", e.get("text"))
        print("   bereinigt:", e.get("bereinigt", "(nichts zu bereinigen)"), e.get("korrekturen", ""))
