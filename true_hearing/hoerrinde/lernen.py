"""Lernen der Hörrinde wie ein Kind: gehörte Sätze mit bekanntem Wortlaut, ohne Zeitangabe je Laut.

Das Netz bekommt den Satz als Lautfolge mit Wortgrenzen. Wann welcher Laut kam, findet es selbst (CTC: alle
zeitlichen Zuordnungen werden zusammen bewertet). Sobald es die Laute grob findet, ordnet es sie selbst zeitlich zu
und lernt daran auch die einzelnen Merkmale (wie das Kind, das erst Wörter, dann ihre Teile unterscheidet).

Aufruf:  python -m true_hearing.hoerrinde.lernen vorbereiten LISTE.tsv ORDNER     (Zeilen: wav<TAB>text)
         python -m true_hearing.hoerrinde.lernen lernen ORDNER MODELL.pt [minuten] [pruef_anteil]
"""
import glob
import json
import os
import random
import sys
import time

import numpy as np

from .laute import ZEICHEN, LAUTE, GRENZE, NR, satz_zu_zeichen, merkmale
from .merkmale import boden_folgen, huellen_log, zusammensetzen, netz_bauen


def wav_lesen(pfad, rate=16000):
    import subprocess
    roh = subprocess.run(["ffmpeg", "-v", "quiet", "-i", pfad, "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(roh, np.float32)


def vorbereiten(liste, ordner, je_datei=400):
    os.makedirs(ordner, exist_ok=True)
    zeilen = [z.rstrip("\n").split("\t") for z in open(liste, encoding="utf-8") if "\t" in z]
    teil, nr = {"x": [], "y": [], "name": []}, len(glob.glob(os.path.join(ordner, "teil_*.npz")))
    from ..ohr import Schnecke
    s = Schnecke()
    for k, (wav, text, *sprecher) in enumerate(zeilen):
        try:
            ton = wav_lesen(wav)
        except Exception:
            continue
        y = satz_zu_zeichen(text)
        if len(ton) < 8000 or not y:
            continue
        x = huellen_log(ton, schnecke=s).T.astype(np.float16)       # (Zeit, 64); Neueinsatz-Spur erst beim Lernen
        if len(x) < 2 * len(y):
            continue
        teil["x"].append(x)
        teil["y"].append(np.array(y, np.int16))
        teil["name"].append((sprecher[0] if sprecher else os.path.basename(wav)))
        if len(teil["x"]) >= je_datei:
            np.savez(os.path.join(ordner, f"teil_{nr:04d}.npz"), x=np.array(teil["x"], dtype=object),
                     y=np.array(teil["y"], dtype=object), name=np.array(teil["name"]))
            nr += 1
            print("gespeichert", nr, k + 1, "/", len(zeilen), flush=True)
            teil = {"x": [], "y": [], "name": []}
    if teil["x"]:
        np.savez(os.path.join(ordner, f"teil_{nr:04d}.npz"), x=np.array(teil["x"], dtype=object),
                 y=np.array(teil["y"], dtype=object), name=np.array(teil["name"]))
        print("gespeichert", nr + 1, len(zeilen), flush=True)


def laden(ordner):
    """Alle aufbereiteten Teile eines oder mehrerer Ordner (durch Komma getrennt)."""
    xs, ys, namen = [], [], []
    for o in ordner.split(","):
        for f in sorted(glob.glob(os.path.join(o, "teil_*.npz"))):
            d = np.load(f, allow_pickle=True)
            xs += list(d["x"])
            ys += list(d["y"])
            namen += list(d["name"])
    return xs, ys, namen


def mit_laerm(log, rng=np.random):
    """Alltagsgeräusch dazumischen (wie ein Kind, das nie in Stille lernt): Dauerrauschen mit zufälliger Klangfarbe
    und schwankendem Pegel, 0 bis 20 dB unter der Sprache. Hüllen-Leistungen addieren sich. log (64, T)."""
    C, T = log.shape
    farbe = np.cumsum(rng.randn(C)) * 0.3
    farbe -= farbe.mean()
    schwank = np.repeat(rng.randn(T // 25 + 1) * 0.5, 25)[:T]
    pegel = np.percentile(log, 80) - rng.uniform(0, 20) / 8.7      # dB -> natürlicher Log der Hülle (~ Amplitude^0,3)
    rausch = pegel + farbe[:, None] + schwank[None, :] + rng.randn(C, T) * 0.3
    return np.logaddexp(log, rausch)


def voll(x, laerm=False, rng=np.random):
    """Gespeicherte Hüllen (Zeit, 64) -> Eingang der Hörrinde (Zeit, 128) mit Gewöhnung und Neueinsatz-Spur."""
    log = x.astype(np.float32).T
    if laerm:
        log = mit_laerm(log, rng)
    return zusammensetzen(log, boden_folgen(log)[0])


def stapel_voll(liste, laerm_anteil=0.5):
    """Wie voll(), aber für einen ganzen Stapel auf einmal (Gewöhnung für alle Sätze gemeinsam gerechnet)."""
    T = max(len(x) for x in liste)
    logs = np.zeros((len(liste), 64, T), np.float32)
    for b, x in enumerate(liste):
        l = x.astype(np.float32).T
        if random.random() < laerm_anteil:
            l = mit_laerm(l)
        logs[b, :, :l.shape[1]] = l
        logs[b, :, l.shape[1]:] = l[:, -1:]                       # auffüllen (hinten, stört nichts davor)
    boden, _ = boden_folgen(logs.reshape(-1, T))
    boden = boden.reshape(len(liste), 64, T)
    return np.stack([zusammensetzen(logs[b], boden[b]) for b in range(len(liste))])


def gieriger_text(p):
    """Laut-Wahrscheinlichkeiten -> Lautfolge (gleiche hintereinander zusammenfassen, Leer weglassen)."""
    k = p.argmax(-1)
    out, alt = [], -1
    for z in k:
        if z != alt and z != 0:
            out.append(int(z))
        alt = z
    return out


def abstand(a, b):
    d = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        vor, d[0] = d[0], i
        for j in range(1, len(b) + 1):
            vor, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, vor + (a[i - 1] != b[j - 1]))
    return d[len(b)]


def pruefen(netz, xs, ys, dev="cpu"):
    import torch
    netz.eval()
    fehler = n = 0
    gfehler = gn = 0
    with torch.no_grad():
        for x, y in zip(xs, ys):
            laut, _, _ = netz(torch.from_numpy(voll(x))[None].to(dev))
            h = gieriger_text(torch.softmax(laut[0], -1).cpu().numpy())
            y = list(y)
            ohne = [z for z in y if z != NR[GRENZE]]
            fehler += abstand([z for z in h if z != NR[GRENZE]], ohne)
            n += len(ohne)
            gfehler += abs(h.count(NR[GRENZE]) - y.count(NR[GRENZE]))
            gn += y.count(NR[GRENZE])
    netz.train()
    return fehler / max(1, n), gfehler / max(1, gn)


def lernen(ordner, modell, minuten=60.0, pruef_anteil=0.05, faeden=None, pruef_namen=None):
    import torch
    torch.set_num_threads(int(faeden or os.environ.get("HOERRINDE_FAEDEN", "8")))
    dev = os.environ.get("HOERRINDE_GERAET", "cpu")          # "cuda" = Grafikkarte (bei AMD über ROCm)
    if dev != "cpu":
        torch.cuda.set_per_process_memory_fraction(float(os.environ.get("HOERRINDE_VRAM_ANTEIL", "0.35")))
    random.seed(1)
    torch.manual_seed(1)
    xs, ys, namen = laden(ordner)
    idx = list(range(len(xs)))
    if pruef_namen:                                         # Prüfung mit Sprechern, die nie gelernt wurden
        pr = [i for i in idx if any(namen[i].startswith(p) for p in pruef_namen)]
    else:
        random.shuffle(idx)
        pr = idx[:max(1, int(len(idx) * pruef_anteil))]
    ps = set(pr)
    lern = [i for i in idx if i not in ps]
    print(f"Sätze: lernen {len(lern)}, prüfen {len(pr)}, Stunden {sum(len(xs[i]) for i in lern) / 360000:.2f}", flush=True)
    netz = netz_bauen()
    if os.path.exists(modell):
        netz.load_state_dict(torch.load(modell, map_location="cpu"))
        print("weiter mit", modell)
    netz.to(dev)
    opt = torch.optim.AdamW(netz.parameters(), lr=2e-3, weight_decay=1e-4)
    ctc = torch.nn.CTCLoss(blank=0, zero_infinity=True)
    mk_tab = torch.tensor([merkmale(z) if z in LAUTE else [0.0] * 16 for z in ZEICHEN]).to(dev)
    ende = time.time() + minuten * 60
    schritt, bestes, verlauf = 0, 9.9, []
    lern.sort(key=lambda i: len(xs[i]))
    stapel = [lern[k:k + 16] for k in range(0, len(lern), 16)]
    while time.time() < ende:
        random.shuffle(stapel)
        for st in stapel:
            if time.time() >= ende:
                break
            T = max(len(xs[i]) for i in st)
            x = torch.from_numpy(stapel_voll([xs[i] for i in st]))
            x = x.to(dev)
            x = x * (1 + 0.1 * torch.randn(len(st), 1, 1, device=dev)) + 0.05 * torch.randn_like(x)   # leichte Unterschiede
            tl = torch.tensor([(len(xs[i]) + 1) // 2 for i in st])   # Laute im halben Takt
            y = torch.cat([torch.from_numpy(ys[i].astype(np.int64)) for i in st])
            yl = torch.tensor([len(ys[i]) for i in st])
            laut, mk, _ = netz(x)
            lp = torch.log_softmax(laut, -1)
            verlust = ctc(lp.transpose(0, 1), y.to(dev), tl, yl)
            if schritt > 1500:                              # selbst zuordnen, dann Merkmale je Zeitpunkt lernen
                with torch.no_grad():
                    ziel = lp.argmax(-1)
                laut_ja = (ziel > 0) & (ziel < len(ZEICHEN) - 1)
                if laut_ja.any():
                    verlust = verlust + 0.3 * torch.nn.functional.binary_cross_entropy_with_logits(
                        mk[laut_ja], mk_tab[ziel[laut_ja]])
            opt.zero_grad()
            verlust.backward()
            torch.nn.utils.clip_grad_norm_(netz.parameters(), 5.0)
            opt.step()
            schritt += 1
            if schritt % 200 == 0:
                lf, gf = pruefen(netz, [xs[i] for i in pr[:300]], [ys[i] for i in pr[:300]], dev)
                verlauf.append({"schritt": schritt, "verlust": round(float(verlust.detach()), 3), "lautfehler": round(lf, 3),
                                "grenzfehler": round(gf, 3), "min": round((time.time() - ende) / 60 + minuten, 1)})
                print(json.dumps(verlauf[-1]), flush=True)
                if lf < bestes:
                    bestes = lf
                    torch.save({k: v.cpu() for k, v in netz.state_dict().items()}, modell)
    lf, gf = pruefen(netz, [xs[i] for i in pr], [ys[i] for i in pr], dev)
    if lf < bestes:
        torch.save({k: v.cpu() for k, v in netz.state_dict().items()}, modell)
    print("ENDE lautfehler", round(min(lf, bestes), 3), "grenzfehler", round(gf, 3), flush=True)
    return verlauf


if __name__ == "__main__":
    if sys.argv[1] == "vorbereiten":
        vorbereiten(sys.argv[2], sys.argv[3])
    else:
        lernen(sys.argv[2], sys.argv[3], float(sys.argv[4]) if len(sys.argv) > 4 else 60.0,
               pruef_namen=sys.argv[5].split(",") if len(sys.argv) > 5 else None)
