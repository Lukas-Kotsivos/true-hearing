"""Versuch: vorgesummte Melodien wiedererkennen (Query by Humming).
1) Formen: Ausschnitte bekannter Lieder, versetzt, schneller/langsamer, ungenau getroffen, ab und zu ein Ton verschluckt.
2) Echter Ton: dieselben Ausschnitte als gesummter Ton (Grundton + wenige Obertöne, Vibrato), durch den ganzen Hörweg.
Zufällige Melodien prüfen, ob Fremdes fälschlich erkannt wird."""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from true_hearing import Hoerweg
from true_hearing.musik import Melodiegedaechtnis, form_aus_noten
from true_hearing.musik.bekannte_lieder import LIEDER

R = np.random.default_rng(7)

def ausschnitt(l, k):
    a = int(R.integers(0, len(l["noten"]) - k + 1))
    n = np.array(l["noten"][a:a + k], float); d = np.array(l["dauer"][a:a + k], float)
    return n, d

def verfremden(n, d, jitter=0.35, verschlucken=0.1):
    n = n + R.uniform(-7, 7) + R.normal(0, jitter, n.size)
    d = d * R.uniform(0.6, 1.6) * np.exp(R.normal(0, 0.12, d.size))
    keep = R.random(n.size) > verschlucken; keep[:2] = True
    return n[keep], d[keep]

def summen(n, d, schlag_s=0.35, rate=16000):
    teile = []
    for h, dd in zip(n, d):
        t = np.arange(int(rate * dd * schlag_s)) / rate
        f = 440 * 2 ** ((h - 69) / 12) * (1 + 0.006 * np.sin(2 * np.pi * 5.5 * t))
        ph = 2 * np.pi * np.cumsum(f) / rate
        y = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)
        teile.append(0.15 * y * np.minimum(1, np.minimum(t / 0.03, (t[-1] - t + 1e-3) / 0.04)))
        teile.append(np.zeros(int(0.03 * rate)))
    return np.concatenate(teile).astype(np.float32)

mg = Melodiegedaechtnis(startwissen=True)
erg = {}
for k in (4, 5, 6, 8, 10):
    ok = fremd = top = 0; N = 120
    for i in range(N):
        name = list(LIEDER)[i % len(LIEDER)]
        n, d = verfremden(*ausschnitt(LIEDER[name], k))
        r = mg.erkennen(form_aus_noten(n, d))
        ok += r["erkannt"] == name
        top += r["kandidaten"][0]["lied"] == name
        zn = 60 + np.cumsum(R.choice([-4, -3, -2, -1, 0, 1, 2, 3, 5], k)); zd = R.choice([.5, 1, 1, 2], k)
        fremd += mg.erkennen(form_aus_noten(zn, zd))["erkannt"] is not None
    erg[f"formen_{k}_toene"] = {"erkannt": round(ok / N, 3), "an_erster_stelle": round(top / N, 3), "fremd_falsch_erkannt": round(fremd / N, 3)}
    print(k, erg[f"formen_{k}_toene"], flush=True)

hw = Hoerweg(musikgedaechtnis=mg)
for k in (6, 8):
    ok = top = 0; N = 32
    for i in range(N):
        name = list(LIEDER)[i % len(LIEDER)]
        n, d = verfremden(*ausschnitt(LIEDER[name], k), verschlucken=0.0)
        e = hw(summen(n, d))
        ok += e["rechts"]["lied"]["erkannt"] == name
        top += e["rechts"]["lied"]["kandidaten"][0]["lied"] == name
    erg[f"gesummt_{k}_toene"] = {"erkannt": round(ok / N, 3), "an_erster_stelle": round(top / N, 3)}
    print("gesummt", k, erg[f"gesummt_{k}_toene"], flush=True)
print(json.dumps(erg, ensure_ascii=False))
