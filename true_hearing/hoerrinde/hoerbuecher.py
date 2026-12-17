"""Lernstoff aus vorgelesenen deutschen Hörbüchern (Multilingual LibriSpeech, Meta, Lizenz CC BY 4.0).

Liest die Parquet-Teile (Ton + Wortlaut + Sprecher), rechnet mit mehreren Prozessorkernen die Schnecke und speichert
nur die Hüllen je Ort (Zeit, 64, halbe Genauigkeit) mit der Lautfolge. Die gepackten Originale können danach weg.
Aufruf: python -m true_hearing.hoerrinde.hoerbuecher TEIL.parquet ZIELORDNER [kerne]
"""
import os
import subprocess
import sys
from multiprocessing import Pool

import numpy as np

from .laute import satz_zu_zeichen
from .merkmale import huellen_log

_S = None


def _dekodieren(arg):
    roh, text, sprecher, vorsilbe = arg
    try:
        ton = np.frombuffer(subprocess.run(["ffmpeg", "-v", "quiet", "-i", "-", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                                           input=roh, capture_output=True, check=True).stdout, np.float32)
    except Exception:
        return None
    return ton, text, sprecher, vorsilbe


def aufbereiten_gpu(parquet, ziel, kerne=3, je_datei=500, vorsilbe="mls", vram_anteil=0.35):
    """Wie aufbereiten, aber die Schnecke rechnet die Grafikkarte (nur teilweise ausgelastet); der Prozessor entpackt
    nur den Ton (wenige Kerne)."""
    import torch
    import pyarrow.parquet as pq
    from .schnecke_gpu import huellen_log_gpu
    torch.set_num_threads(2)
    torch.cuda.set_per_process_memory_fraction(vram_anteil)
    os.makedirs(ziel, exist_ok=True)
    nr = len([f for f in os.listdir(ziel) if f.startswith("teil_")])
    t = pq.read_table(parquet, columns=["audio", "transcript", "speaker_id"])
    zeilen = [(a["bytes"], tx, sp, vorsilbe) for a, tx, sp in zip(t.column("audio").to_pylist(),
              t.column("transcript").to_pylist(), t.column("speaker_id").to_pylist())]
    del t
    print(parquet, len(zeilen), "Sätze (Grafikkarte)", flush=True)
    teil = []
    with Pool(kerne) as p:
        for r in p.imap(_dekodieren, zeilen, chunksize=8):
            if r is None:
                continue
            ton, text, sprecher, vs = r
            y = satz_zu_zeichen(text)
            if len(ton) < 16000 or not y:
                continue
            x = huellen_log_gpu(ton).T.astype(np.float16)
            if len(x) < 2 * len(y):
                continue
            teil.append((x, np.array(y, np.int16), f"{vs}{sprecher}"))
            if len(teil) >= je_datei:
                _speichern(ziel, nr, teil)
                nr += 1
                teil = []
    if teil:
        _speichern(ziel, nr, teil)


def _eins(arg):
    global _S
    roh, text, sprecher, vorsilbe = arg
    if _S is None:
        from ..ohr import Schnecke
        _S = Schnecke()
    try:
        ton = np.frombuffer(subprocess.run(["ffmpeg", "-v", "quiet", "-i", "-", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                                           input=roh, capture_output=True, check=True).stdout, np.float32)
    except Exception:
        return None
    y = satz_zu_zeichen(text)
    if len(ton) < 16000 or not y:
        return None
    x = huellen_log(ton, schnecke=_S).T.astype(np.float16)
    if len(x) < 2 * len(y):
        return None
    return x, np.array(y, np.int16), f"{vorsilbe}{sprecher}"


def aufbereiten(parquet, ziel, kerne=10, je_datei=500, vorsilbe="mls"):
    import pyarrow.parquet as pq
    os.makedirs(ziel, exist_ok=True)
    nr = len([f for f in os.listdir(ziel) if f.startswith("teil_")])
    t = pq.read_table(parquet, columns=["audio", "transcript", "speaker_id"])
    zeilen = [(a["bytes"], tx, sp, vorsilbe) for a, tx, sp in zip(t.column("audio").to_pylist(), t.column("transcript").to_pylist(),
                                                         t.column("speaker_id").to_pylist())]
    del t
    print(parquet, len(zeilen), "Sätze", flush=True)
    teil = []
    with Pool(kerne) as p:
        for r in p.imap(_eins, zeilen, chunksize=8):
            if r is None:
                continue
            teil.append(r)
            if len(teil) >= je_datei:
                _speichern(ziel, nr, teil)
                nr += 1
                teil = []
    if teil:
        _speichern(ziel, nr, teil)


def _speichern(ziel, nr, teil):
    np.savez(os.path.join(ziel, f"teil_{nr:04d}.npz"), x=np.array([r[0] for r in teil], dtype=object),
             y=np.array([r[1] for r in teil], dtype=object), name=np.array([r[2] for r in teil]))
    print("gespeichert", nr, flush=True)


if __name__ == "__main__":
    f = aufbereiten_gpu if os.environ.get("HOERRINDE_GRAFIKKARTE") == "an" else aufbereiten
    f(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 10,
      vorsilbe=sys.argv[4] if len(sys.argv) > 4 else "mls")
