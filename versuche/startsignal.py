"""Versuch: Startsignal ("los") wie beim Menschen. Lücke zwischen Sprechende und "los", Fehlstarts in Denkpausen.

Aufruf: python3 versuche/startsignal.py DATEI.wav ... [--strom]   (--strom: mit fortlaufendem Wortfeld, sonst nur Ton)
Wahres Ende = letzter lauter Rahmen der Datei. Ein "los" vor dem wahren Ende ist ein Fehlstart.
"""
import sys
import time
import wave

import numpy as np

sys.path.insert(0, ".")
from true_hearing.strom import HoerStrom
from true_hearing import wechsel as _w

PROBEN = []                                   # Mitschnitt: Hinweise bei 0,2 / 0,3 / 0,5 / 0,8 s Pause
_alt = _w.Wechsel._entscheiden


def _mit(self, stille):
    for g in (0.2, 0.3, 0.5, 0.8):
        if g <= stille < g + 0.0101:
            h = dict(self.bewertet)
            h.update(self._wort_hinweise())
            PROBEN.append((round(self.laut_ende, 2), g, {k: v for k, v in h.items() if v}))
    return _alt(self, stille)


_w.Wechsel._entscheiden = _mit


def lesen(p):
    with wave.open(p) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        if w.getnchannels() > 1:
            x = x.reshape(-1, w.getnchannels()).mean(1)
        r = w.getframerate()
    if r != 16000:
        x = np.interp(np.arange(0, len(x), r / 16000), np.arange(len(x)), x).astype(np.float32)
    return x


def lauf(p, strom=False, echtzeit=False):
    x = np.concatenate([lesen(p), np.zeros(int(2.0 * 16000), np.float32)])
    m = []
    s_ref = {}

    def melden(e):
        e = dict(e)
        e["_t"] = s_ref["s"].zeit_s
        m.append(e)
    if strom:
        from true_hearing.wortfeld_strom import WortStrom
        s = HoerStrom(strom=lambda me: WortStrom(melden=me, vorausschau=3), melden=melden)
    else:
        s = HoerStrom(schnell=lambda a, r: "", melden=melden, hintergrund=False)
    s_ref["s"] = s
    t0 = time.monotonic()
    for i in range(0, len(x), 320):
        s.hinein(x[i:i + 320])
        if echtzeit:
            warte = t0 + (i + 320) / 16000 - time.monotonic()
            if warte > 0:
                time.sleep(warte)
    ende = s.wechsel.laut_ende
    n = len(m)
    ws = s.ws
    s.ws = None
    if ws is not None:
        ws.schluss()                              # Wortfeld freigeben (es hält sonst die Rechensperre)
    return m[:n], ende


if __name__ == "__main__":
    strom = "--strom" in sys.argv
    dateien = [a for a in sys.argv[1:] if not a.startswith("--")]
    luecken, fehl, ohne = [], 0, 0
    bereit_l, bereit_fehl = [], 0
    for p in dateien:
        m, ende = lauf(p, strom=strom, echtzeit=strom)
        los = [e for e in m if e["art"] == "los"]
        vor = [e for e in los if e["_t"] < ende - 0.05]
        nach = [e for e in los if e["_t"] >= ende - 0.05]
        halten = [e for e in m if e["art"] == "halten"]
        ber = [e for e in m if e["art"] == "bereit"]
        ber_vor = [e for e in ber if e["_t"] < ende - 0.05]
        ber_nach = [e for e in ber if e["_t"] >= ende - 0.05]
        bereit_fehl += len(ber_vor)
        if ber_nach:
            bereit_l.append(ber_nach[0]["_t"] - ende)
        endem = [e for e in m if e["art"] == "ende"]
        fehl += len(vor)
        if nach:
            luecken.append(nach[0]["_t"] - ende)
        else:
            ohne += 1
        if "--proben" in sys.argv:
            for pr in PROBEN:
                print("   ", "ENDE" if abs(pr[0] - ende) < 0.06 else "mitte", pr)
        PROBEN.clear()
        print(p.split("/")[-1], f"Ende {ende:.2f}s",
              "| los nach", f"{nach[0]['_t'] - ende:.2f}s" if nach else "-",
              nach[0]["hinweise"] if nach else "",
              "| Fehlstarts", [(round(e["_t"], 2), e["hinweise"]) for e in vor],
              "| halten", len(halten),
              "| bereit nach", f"{ber_nach[0]['_t'] - ende:.2f}s" if ber_nach else "-", "falsch", len(ber_vor),
              "| Wörter beim los:", nach[0].get("letzte_woerter", "") if nach else "",
              "| ende nach", f"{endem[-1]['_t'] - ende:.2f}s" if endem else "-")
    if luecken:
        print(f"\nLücke Mittel {np.mean(luecken):.2f}s Median {np.median(luecken):.2f}s Max {max(luecken):.2f}s,"
              f" Fehlstarts {fehl} bei {len(dateien)} Dateien, ohne los {ohne}")
    if bereit_l:
        print(f"bereit: Mittel {np.mean(bereit_l):.2f}s Median {np.median(bereit_l):.2f}s, an Satzgrenzen mitten im"
              f" Redebeitrag {bereit_fehl} (dort wird die Antwort nur bereitgelegt und wieder verworfen)")
