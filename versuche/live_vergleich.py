"""Versuch: Verstehen in Echtzeit. Aufnahmen werden im echten Tempo eingespielt (20-ms-Stücke), wie ein Mikrofon.
Verglichen werden:
  satz     : bisher, ganze Aufnahme nach dem Sprechende erkennen (Cohere Transcribe 2.0, groß oder klein)
  silbe    : HoerStrom, kleine Satz-Erkennung bei jedem Silbenkern neu (Takt folgt dem Sprecher)
  strom    : fortlaufender Erkenner (Nemotron 3.5 Streaming), jeder Laut nur einmal gerechnet
Gemessen je Aufnahme: Zeit vom Sprechende bis der Text vollständig ist, Anteil der Wörter, die schon vor dem
Sprechende dastanden, Wortfehler gegen den Bezugstext.
Aufruf (Wortfeld-Venv): python versuche/live_vergleich.py ART [vorausschau] wav...   (ART: satz-klein, satz-gross, silbe, strom)
"""
import json, os, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("HIP_VISIBLE_DEVICES", ""); os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
import numpy as np, soundfile as sf

BEZUG = {"Annika": "Hey du, da bist du ja endlich. Ich hab vorhin an dich gedacht, ehrlich. Erzähl mal, wie war dein Tag?",
         "Jule": "Hey du, da bist du ja endlich. Ich hab vorhin an dich gedacht, ehrlich. Erzähl mal, wie war dein Tag?",
         "B_deutsch": "Ich freue mich wirklich sehr, dass die Übersetzung jetzt so gut klappt."}


def woerter(t):
    return [w.strip(".,!?;:\"'").lower() for w in (t or "").split() if w.strip(".,!?;:\"'")]


def wortfehler(ref, hyp):
    r, h = woerter(ref), woerter(hyp)
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        alt, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            alt, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, alt + (r[i - 1] != h[j - 1]))
    return d[len(h)] / max(1, len(r))


def lies(p):
    y, r = sf.read(p, dtype="float32")
    if y.ndim > 1:
        y = y.mean(1)
    if r != 16000:
        y = np.interp(np.linspace(0, len(y) - 1, int(len(y) * 16000 / r)), np.arange(len(y)), y).astype(np.float32)
    return y


def sprechende(y):
    pg = np.sqrt(np.convolve(y ** 2, np.ones(320) / 320, "same"))
    laut = np.where(pg > max(10 ** (-40 / 20), 4 * np.percentile(pg, 10)))[0]
    return laut[-1] / 16000 if laut.size else len(y) / 16000


def satz_erkenner(name):
    import torch
    from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor
    torch.set_num_threads(int(os.environ.get("FAEDEN", "6")))
    proz = AutoProcessor.from_pretrained(name)
    mod = AutoModelForSpeechSeq2Seq.from_pretrained(name, dtype=torch.bfloat16).eval()
    sperre = threading.Lock()

    def erkennen(a, rate=16000):
        with sperre, torch.inference_mode():
            e = proz.apply_transcription_request(a, language="de").to(mod.device, dtype=mod.dtype)
            return proz.decode(mod.generate(**e), skip_special_tokens=True, audio_chunk_index=e["audio_chunk_index"])[0].strip()
    erkennen(np.zeros(16000, np.float32))
    return erkennen


def abspielen(y, hinein, start):
    """Im echten Tempo einspielen: 20-ms-Stücke, jedes erst, wenn seine Zeit gekommen ist."""
    for i in range(0, len(y), 320):
        warte = start + (i + 320) / 16000 - time.monotonic()
        if warte > 0:
            time.sleep(warte)
        hinein(y[i:i + 320])


def lauf(art, pfad, satz=None, vorausschau=6):
    y = lies(pfad)
    name = os.path.basename(pfad)[:-4]
    ref = BEZUG.get(name.split("_")[0] if not name.startswith("B_") else "B_deutsch", "")
    ende = sprechende(y)
    zeilen = []                                     # (zeit nach Start, Text bis dahin)
    cpu0 = time.process_time()
    start = time.monotonic()
    if art.startswith("satz"):
        abspielen(y, lambda s: None, start)
        text = satz(y)
        zeilen.append((time.monotonic() - start, text))
    elif art == "silbe":
        from true_hearing.strom import HoerStrom
        fertig = threading.Event()
        phrasen = []

        def melden(m):
            if m["art"] == "teil":
                zeilen.append((time.monotonic() - start, " ".join(phrasen + [" ".join(s.hypo)]).strip()))
            elif m["art"] == "phrase":
                phrasen.append(m["text"])
                zeilen.append((time.monotonic() - start, " ".join(phrasen).strip()))
            elif m["art"] == "ende" and time.monotonic() - start > len(y) / 16000:
                fertig.set()
        s = HoerStrom(schnell=satz, melden=melden)
        abspielen(y, s.hinein, start)
        for _ in range(150):                         # Stille wie im echten Leben, bis die Ende-Erkennung greift
            if fertig.is_set():
                break
            s.hinein(np.zeros(160, np.float32)); time.sleep(0.01)
        if not fertig.is_set():
            s.schluss()
        text = " ".join(phrasen).strip()
    else:
        from true_hearing.wortfeld_strom import WortStrom
        s = WortStrom(melden=lambda m: zeilen.append((time.monotonic() - start, m["text"])), vorausschau=vorausschau)
        abspielen(y, s.hinein, start)
        text = s.schluss()
    ziel = woerter(text)
    # wann stand der vollständige Text da, wie viele Wörter schon vor dem Sprechende
    voll = next((t for t, x in zeilen if woerter(x)[:len(ziel)] == ziel), zeilen[-1][0] if zeilen else None)
    vorher = max([len(woerter(x)) for t, x in zeilen if t <= ende] or [0])
    e = {"art": art + (f"-{vorausschau}" if art == "strom" else ""), "datei": name, "dauer_s": round(len(y) / 16000, 2),
         "sprechende_s": round(ende, 2), "text": text, "wortfehler": round(wortfehler(ref, text), 3) if ref else None,
         "voll_nach_sprechende_s": None if voll is None else round(voll - ende, 2),
         "woerter_vor_sprechende": f"{min(vorher, len(ziel))}/{len(ziel)}",
         "rechenkerne_belegt": round((time.process_time() - cpu0) / max(0.1, time.monotonic() - start), 2)}
    print(json.dumps(e, ensure_ascii=False), flush=True)
    return e


if __name__ == "__main__":
    art = sys.argv[1]
    rest = sys.argv[2:]
    vorausschau = 6
    if rest and rest[0].isdigit():
        vorausschau = int(rest.pop(0))
    satz = None
    if art == "satz-gross":
        satz = satz_erkenner("CohereLabs/cohere-transcribe-2.0")
    elif art in ("satz-klein", "silbe"):
        satz = satz_erkenner("CohereLabs/cohere-transcribe-2.0-nano")
    else:
        from true_hearing.wortfeld_strom import laden
        laden()
    alle = [lauf(art, p, satz, vorausschau) for p in rest]
    vf = [a["voll_nach_sprechende_s"] for a in alle if a["voll_nach_sprechende_s"] is not None]
    wf = [a["wortfehler"] for a in alle if a["wortfehler"] is not None]
    print(json.dumps({"zusammen": alle[0]["art"], "n": len(alle), "voll_nach_sprechende_mittel_s": round(float(np.mean(vf)), 2),
                      "voll_nach_sprechende_max_s": round(float(np.max(vf)), 2), "wortfehler_mittel": round(float(np.mean(wf)), 3),
                      "rechenkerne_belegt_mittel": round(float(np.mean([a["rechenkerne_belegt"] for a in alle])), 2)},
                     ensure_ascii=False), flush=True)
