"""Kleinhirn-Stufe fürs Sprechen: vertonte Stücke Silbe für Silbe nachformen, damit Gefühl, Betonung und Melodie
fließend zusammenspielen.

Im Gehirn: Das Gefühl färbt die Stimme langsam (limbisches System, Insel). Welches Wort betont wird, folgt der
Bedeutung (Sprachnetz, Fokus). Ausgeführt und geglättet wird das Silbe für Silbe von Kehlkopf-Bewegungsrinde,
Basalganglien (Timing der Tonhöhen- und Lautstärkewechsel) und Kleinhirn (weiche Übergänge, keine Sprünge).
Die Tonhöhe bewegt sich dabei auch innerhalb einer Silbe: Anstieg, Gipfel, Abfall.

Hier: Das Stimmmodell (Qwen3-TTS) formt die Grundmelodie aus dem Textsinn. Diese Stufe macht danach drei Dinge.
- Gefühlsfärbung als glatte Kurve: Tonlage und Spannweite gleiten vom Zustand am Anfang zum Zustand am Ende.
- Fokusakzent auf der betonten Silbe des wichtigen Wortes: Tonhöhenbogen innerhalb der Silbe, etwas lauter,
  etwas länger.
- Nahtstelle: Anfangstonhöhe und Anfangslautstärke an das Ende des vorigen Stücks angleichen. Dann gibt es keinen
  Bruch, obwohl in kleinen Stücken gesprochen wird.

Umformung mit PSOLA (Praat, über parselmouth): Tonhöhe und Länge ändern sich, ohne die Klangfarbe zu zerstören.
Bis etwa plus/minus 20 % Tonhöhe klingt das natürlich; darum ist alles begrenzt.
"""
import re

import numpy as np

GRENZE_HT = 3.0                 # höchstens so viele Halbtöne Verschiebung (etwa 19 %)
AKZENT_HT = 1.5                 # Fokusakzent: Gipfel in Halbtönen (Alltagssprache, nicht gespielt)
AKZENT_DB = 1.5
AKZENT_LAENGER = 1.08
NAHT_S = 0.15                   # so lange gleitet der Anfang zum Ende des vorigen Stücks
_VOKAL = re.compile(r"(äu|eu|ei|ai|au|ie|[aeiouäöüy])+", re.I)
_VORSILBEN = ("be", "ge", "ver", "er", "ent", "zer", "emp", "miss")


def _verfuegbar():
    try:
        import parselmouth  # noqa: F401
        return True
    except ImportError:
        return False


def silben_je_wort(text):
    """Grobe Silbenzahl je Wort (Vokalgruppen), für die Zuordnung Wort zu Silbenkern."""
    w = re.findall(r"[A-Za-zÄÖÜäöüß]+", text or "")
    return [(x, max(1, len(_VOKAL.findall(x)))) for x in w]


def betonte_silbe(wort):
    """Deutsch: meist erste Stammsilbe; nach unbetonten Vorsilben die zweite."""
    w = wort.lower()
    n = max(1, len(_VOKAL.findall(w)))
    return 1 if n > 1 and any(w.startswith(v) for v in _VORSILBEN) and len(w) > 4 else 0


def silbenkerne(snd):
    """Silbenkerne: Lautstärke-Gipfel mit Stimme (wie im Ohr: Silbenkerne der linken Hörrinde)."""
    import parselmouth
    from parselmouth.praat import call
    inten = snd.to_intensity(time_step=0.01, minimum_pitch=75)
    t, v = inten.xs(), inten.values[0]
    tonh = snd.to_pitch(time_step=0.01, pitch_floor=75, pitch_ceiling=600)
    kerne = []
    for i in range(1, len(v) - 1):
        if v[i] >= v[i - 1] and v[i] > v[i + 1] and v[i] > np.max(v) - 25:
            f = call(tonh, "Get value at time", float(t[i]), "Hertz", "Linear")
            if f == f and f > 0:                                # stimmhaft
                if kerne and t[i] - kerne[-1][0] < 0.1:
                    if v[i] > kerne[-1][1]:
                        kerne[-1] = (float(t[i]), float(v[i]))
                    continue
                kerne.append((float(t[i]), float(v[i])))
    _ = parselmouth
    return [k[0] for k in kerne]


def _fokus_zeit(kerne, text, fokus, dauer):
    """Zeitfenster der betonten Silbe des Fokusworts (Wortsilben proportional auf die gefundenen Kerne verteilt)."""
    if not fokus or not kerne:
        return None
    sj = silben_je_wort(text)
    gesamt = sum(n for _, n in sj)
    pos = 0
    for w, n in sj:
        if w.lower() == fokus.lower():
            i = pos + betonte_silbe(w)
            k = min(len(kerne) - 1, int(round(i * len(kerne) / max(1, gesamt))))
            mitte = kerne[k]
            links = (kerne[k - 1] + mitte) / 2 if k > 0 else max(0.0, mitte - 0.12)
            rechts = (kerne[k + 1] + mitte) / 2 if k + 1 < len(kerne) else min(dauer, mitte + 0.12)
            return links, mitte, rechts
        pos += n
    return None


def formen(ton, rate, text="", fokus=None, gefuehl_von=(0.0, 1.0), gefuehl_bis=None, anschluss=None, staerke=1.0):
    """Ein vertontes Stück nachformen.
    gefuehl_von/bis: (lage in Halbtönen, spannweite als Faktor) am Anfang und am Ende des Stücks; die Testbench
    reicht den Endzustand ans nächste Stück weiter (gleitet, springt nie).
    anschluss: (f0_hz, db) am Ende des vorigen Stücks oder None.
    -> (ton_neu, {"ende_f0", "ende_db", "fokus_s", "kerne"})."""
    ton = np.asarray(ton, np.float64)
    if not _verfuegbar() or len(ton) < rate * 0.15:
        return ton.astype(np.float32), {"ende_f0": None, "ende_db": None, "fokus_s": None, "kerne": 0}
    import parselmouth
    from parselmouth.praat import call
    gefuehl_bis = gefuehl_bis or gefuehl_von
    snd = parselmouth.Sound(ton, sampling_frequency=rate)
    dauer = snd.get_total_duration()
    man = call(snd, "To Manipulation", 0.01, 75, 600)
    tier = call(man, "Extract pitch tier")
    n = int(call(tier, "Get number of points"))
    punkte = [(call(tier, "Get time from index", i), call(tier, "Get value at index", i)) for i in range(1, n + 1)]
    if not punkte:
        return ton.astype(np.float32), {"ende_f0": None, "ende_db": None, "fokus_s": None, "kerne": 0}
    f0 = np.array([p[1] for p in punkte])
    mitte_hz = float(np.median(f0))
    kerne = silbenkerne(snd)
    fz = _fokus_zeit(kerne, text, fokus, dauer)
    erster_f0 = float(punkte[0][1])
    naht_ht = 0.0
    if anschluss and anschluss[0]:
        naht_ht = float(np.clip(12 * np.log2(anschluss[0] / erster_f0), -GRENZE_HT, GRENZE_HT))
    st = max(0.0, min(1.5, staerke))
    neu = []
    for t, f in punkte:
        a = t / max(dauer, 1e-6)
        lage = gefuehl_von[0] + (gefuehl_bis[0] - gefuehl_von[0]) * a
        spann = gefuehl_von[1] + (gefuehl_bis[1] - gefuehl_von[1]) * a
        rel = 12 * np.log2(f / mitte_hz)
        s = lage * st + (1 + (spann - 1) * st) * rel - rel
        if fz and fz[0] <= t <= fz[2] + 0.08:
            # Bogen in der Silbe: Anstieg bis kurz nach der Mitte, dann Abfall in die nächste Silbe hinein
            gipfel = fz[1] + 0.3 * (fz[2] - fz[1])
            breite = max(0.06, (fz[2] - fz[0]) / 2)
            s += AKZENT_HT * st * np.exp(-0.5 * ((t - gipfel) / breite) ** 2)
        if naht_ht and t < NAHT_S:
            s += naht_ht * 0.5 * (1 + np.cos(np.pi * t / NAHT_S))
        s = float(np.clip(s, -GRENZE_HT, GRENZE_HT))
        neu.append((t, f * 2 ** (s / 12)))
    call(tier, "Remove points between", 0, dauer)
    for t, f in neu:
        call(tier, "Add point", t, f)
    call([tier, man], "Replace pitch tier")
    if fz:
        dt = call(man, "Extract duration tier")
        call(dt, "Add point", max(0.0, fz[0] - 0.01), 1.0)
        call(dt, "Add point", fz[0], AKZENT_LAENGER)
        call(dt, "Add point", fz[2], AKZENT_LAENGER)
        call(dt, "Add point", min(dauer, fz[2] + 0.01), 1.0)
        call([man, dt], "Replace duration tier")
    aus = call(man, "Get resynthesis (overlap-add)").values[0]
    # Lautstärke: Fokussilbe etwas lauter, Anfang an das vorige Stück angleichen
    zeiten = np.arange(len(aus)) / rate
    gain_db = np.zeros(len(aus))
    if fz:
        faktor = AKZENT_LAENGER if fz else 1.0
        a0, a1 = fz[0] * faktor, fz[2] * faktor
        drin = (zeiten >= a0) & (zeiten <= a1)
        gain_db[drin] += AKZENT_DB * st * np.sin(np.pi * (zeiten[drin] - a0) / max(1e-3, a1 - a0))
    rms_db = lambda x: 10 * np.log10(np.mean(x ** 2) + 1e-12)
    anfang = aus[: int(0.1 * rate)]
    if anschluss and anschluss[1] is not None and len(anfang):
        d = float(np.clip(anschluss[1] - rms_db(anfang), -4, 4))
        nah = zeiten < NAHT_S
        gain_db[nah] += d * 0.5 * (1 + np.cos(np.pi * zeiten[nah] / NAHT_S))
    aus = aus * 10 ** (gain_db / 20)
    spitze = np.max(np.abs(aus)) if len(aus) else 0
    if spitze > 0.99:
        aus = aus * (0.99 / spitze)
    ende_f0 = float(neu[-1][1])
    ende_db = rms_db(aus[-int(0.1 * rate):]) if len(aus) >= int(0.1 * rate) else None
    return aus.astype(np.float32), {"ende_f0": round(ende_f0, 1), "ende_db": None if ende_db is None else round(ende_db, 2),
                                    "fokus_s": None if not fz else [round(x, 3) for x in fz], "kerne": len(kerne)}
