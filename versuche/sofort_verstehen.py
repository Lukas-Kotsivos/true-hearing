"""Versuch: Wie schnell ist Sprache verstanden? Ganzer Satz am Ende (wie bisher) gegen fortlaufendes Hören
im Silbentakt (wie das Gehirn: Wörter werden schon während des Sprechens erkannt, Kohorten-Modell).
Läuft im Wortfeld-Venv. Aufruf: python versuche/sofort_verstehen.py MODELL schritt_s wav...
Misst je Datei:
  - Erkennungspunkt je Wort: kürzestes Anfangsstück der Aufnahme, ab dem das Wort richtig und dauerhaft da steht
  - Echtzeit-Nachbau: alle schritt_s neues Stück erkennen (Rechenzeit gemessen), wann steht welches Wort da
  - Zeit vom Sprechende bis zum fertigen Text: ganzer Satz gegen fortlaufend"""
import json, os, sys, time
os.environ.setdefault("HIP_VISIBLE_DEVICES", ""); os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
import numpy as np, soundfile as sf, torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor

torch.set_num_threads(int(os.environ.get("FAEDEN", "6")))
MODELL, SCHRITT = sys.argv[1], float(sys.argv[2])
PROZ = AutoProcessor.from_pretrained(MODELL)
MOD = AutoModelForSpeechSeq2Seq.from_pretrained(MODELL, dtype=torch.bfloat16).eval()


def erkennen(a):
    with torch.inference_mode():
        e = PROZ.apply_transcription_request(a, language="de").to(MOD.device, dtype=MOD.dtype)
        aus = MOD.generate(**e)
        return PROZ.decode(aus, skip_special_tokens=True, audio_chunk_index=e["audio_chunk_index"])[0].strip()


def woerter(t):
    return [w.strip(".,!?;:\"'").lower() for w in t.split() if w.strip(".,!?;:\"'")]


def gemeinsamer_anfang(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


erkennen(np.zeros(16000, np.float32))  # aufwärmen
alle = []
for pfad in sys.argv[3:]:
    y, r = sf.read(pfad, dtype="float32")
    if y.ndim > 1:
        y = y.mean(1)
    if r != 16000:
        y = np.interp(np.linspace(0, len(y) - 1, int(len(y) * 16000 / r)), np.arange(len(y)), y).astype(np.float32)
    dauer = len(y) / 16000
    # Sprechende: letzte Stelle über -40 dB
    pegel = np.sqrt(np.convolve(y ** 2, np.ones(320) / 320, "same"))
    laut = np.where(pegel > 10 ** (-40 / 20))[0]
    ende = (laut[-1] / 16000) if laut.size else dauer
    t0 = time.time(); ganz = erkennen(y); ganz_s = time.time() - t0
    ziel = woerter(ganz)
    # Anfangsstücke im Takt
    punkte = list(np.arange(0.4, dauer, SCHRITT)) + [dauer]
    stuecke = []
    for p in punkte:
        t0 = time.time(); txt = erkennen(y[: int(p * 16000)]); rz = time.time() - t0
        stuecke.append({"bis_s": round(float(p), 2), "rechen_s": round(rz, 3), "text": txt,
                        "richtig_vorne": gemeinsamer_anfang(woerter(txt), ziel)})
    # Erkennungspunkt: ab hier bleibt das Wort richtig (in allen späteren Stücken)
    erk = []
    for i in range(len(ziel)):
        p = None
        for s in reversed(stuecke):
            if s["richtig_vorne"] > i:
                p = s["bis_s"]
            else:
                break
        erk.append(p)
    # Echtzeit-Nachbau: Erkennung startet, sobald die vorige fertig ist und SCHRITT neue Sekunden da sind
    uhr, letzte, anzeige = 0.0, 0.0, {}
    zeiten = {s["bis_s"]: s for s in stuecke}
    folge = sorted(zeiten)
    while True:
        frei = [p for p in folge if p > letzte and p <= max(uhr, p if p >= dauer - 1e-6 and uhr >= dauer else uhr)]
        if not frei:
            nxt = [p for p in folge if p > letzte]
            if not nxt:
                break
            uhr = max(uhr, nxt[0]); continue
        p = frei[-1]; s = zeiten[p]
        uhr = max(uhr, p) + s["rechen_s"]; letzte = p
        for i in range(s["richtig_vorne"]):
            anzeige.setdefault(i, uhr)
    verzug = [round(anzeige[i] - erk[i], 2) for i in range(len(ziel)) if i in anzeige and erk[i] is not None]
    fertig_fortlaufend = max(anzeige.values()) - ende if anzeige else None
    e = {"datei": os.path.basename(pfad), "modell": MODELL.split("/")[-1], "dauer_s": round(dauer, 2),
         "sprechende_s": round(float(ende), 2), "text": ganz,
         "ganz_am_ende_fertig_nach_s": round(dauer - ende + ganz_s, 2),
         "fortlaufend_fertig_nach_s": None if fertig_fortlaufend is None else round(fertig_fortlaufend, 2),
         "wort_erkennungspunkte_s": erk, "wort_angezeigt_s": [round(anzeige.get(i, -1), 2) for i in range(len(ziel))],
         "verzug_hinter_erkennungspunkt_s": {"mittel": round(float(np.mean(verzug)), 2) if verzug else None,
                                              "max": max(verzug) if verzug else None},
         "rechenzeit_je_stueck_s": {"mittel": round(float(np.mean([s["rechen_s"] for s in stuecke])), 3),
                                     "max": round(max(s["rechen_s"] for s in stuecke), 3)}}
    alle.append(e)
    print(json.dumps(e, ensure_ascii=False), flush=True)
