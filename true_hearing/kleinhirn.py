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
WEITER = 0.7                    # so stark wird ein neues Stück zur Lage/Lautstärke des vorigen hingezogen
NAHT_S = 0.15                   # so lange gleitet der Anfang zum Ende des vorigen Stücks
F0_UNTEN, F0_OBEN = 100, 600    # Suchbereich der Tonhöhe (Frauenstimme; tiefer erzeugt Oktavfehler)
LAGE_HT = 6.0                   # so weit darf ein ganzes Stück auf die Grundlinie verschoben werden
DEKLINATION_HT_S = 0.3          # Grundlinie sinkt im Satz um so viel je Sekunde
NEUANSATZ_HT = 0.3              # neuer Satz setzt knapp unter der ersten Grundlinie an
NEUANSATZ_FREI = 2.0            # natürlicher Neuansatz an einer Naht im Satz (am Stück gemessen: Median 0,9)
NEUANSATZ_FREI_SATZ = 4.0       # nach Satzende darf neu angesetzt werden
NAHT_HT = 5.0
SPANNE_SPIEL = 1.3              # ein Stück darf so viel weiter ausschwingen als die laufende Rede
SPANNE_MIN = 0.6
SPANNE_HT_MAX = 6.0
TEMPO_START = 4.0               # Silben je Sekunde, gemessen an der Stimme am Stück (4,1)
TEMPO_MIN_FAKTOR = 0.5
SATZENDE_LAENGER = 1.2
LAUT_WEITER = 0.9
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


def _plan_aus(anschluss):
    """Alter Anschluss (2 oder 4 Werte) oder neuer Sprechplan (dict) -> dict."""
    if not anschluss:
        return {}
    if isinstance(anschluss, dict):
        return dict(anschluss)
    w = list(anschluss) + [None] * 4
    return {"ende_f0": w[0], "ende_db": w[1], "mitte_f0": w[2], "mitte_db": w[3]}


def _ht(hz):
    return 12 * np.log2(np.asarray(hz, np.float64) / 100.0)


def pausen_kuerzen(ton, rate, hoechstens_s=0.18):
    """Stille innerhalb eines Stücks auf höchstens hoechstens_s kürzen (das Stimmmodell dehnt Einschübe wie
    "Oh ... wie schön" oft unnatürlich lang)."""
    ton = np.asarray(ton, np.float32)
    f = int(0.01 * rate)
    if len(ton) < 4 * f:
        return ton
    n = len(ton) // f
    db = 10 * np.log10(np.mean(ton[: n * f].reshape(n, f) ** 2, axis=1) + 1e-12)
    still = db < np.max(db) - 35
    teile, i = [], 0
    while i < n:
        j = i
        while j < n and still[j] == still[i]:
            j += 1
        a, e = i * f, j * f
        if still[i] and 0 < i and j < n and (e - a) > hoechstens_s * rate:
            h = int(hoechstens_s * rate / 2)
            teile += [ton[a: a + h], ton[e - h: e]]
        else:
            teile.append(ton[a:e])
        i = j
    teile.append(ton[n * f:])
    return np.concatenate(teile)


def formen(ton, rate, text="", fokus=None, gefuehl_von=(0.0, 1.0), gefuehl_bis=None, anschluss=None, staerke=1.0,
           tempo_an=True):
    """Ein vertontes Stück nachformen, als nächster Teil EINER geplanten Äußerung.
    gefuehl_von/bis: (lage in Halbtönen, spannweite als Faktor) am Anfang und am Ende des Stücks; die Testbench
    reicht den Endzustand ans nächste Stück weiter (gleitet, springt nie).
    anschluss: der Sprechplan, den das vorige Stück zurückgegeben hat (info), oder None beim ersten Stück.
    Ältere Form (f0_ende, db_ende[, f0_mitte, db_mitte]) geht auch.
    Wie im Gehirn plant die Sprechmotorik nicht Stück für Stück neu, sondern führt einen Plan fort:
    - Grundlinie: die untere Tonlage sinkt im Satz langsam ab (Deklination) und setzt am Satzanfang wieder an.
      Jedes Stück wird mit seiner Grundlinie auf diesen Plan gesetzt, seine eigene Melodie bleibt erhalten.
    - Spannweite: ein Stück, das viel weiter ausschwingt als die laufende Rede, wird eingefangen.
    - Naht: der Anfang setzt dort an, wo das vorige Stück aufhörte; ein kleiner natürlicher Neuansatz bleibt.
    - Tempo: das Kleinhirn hält den Sprechtakt; zu langsam gedehnte Stücke werden auf das laufende Tempo
      gebracht (Satzende darf etwas länger bleiben).
    - Lautstärke: das ganze Stück auf die laufende Lautstärke, der Anfang weich an das Ende des vorigen.
    -> (ton_neu, info) mit info = neuer Sprechplan plus ende_f0, ende_db, mitte_f0, mitte_db, fokus_s, kerne."""
    ton = np.asarray(ton, np.float64)
    plan = _plan_aus(anschluss)
    leer = {"ende_f0": plan.get("ende_f0"), "ende_db": plan.get("ende_db"), "mitte_f0": plan.get("mitte_f0"),
            "mitte_db": plan.get("mitte_db"), "fokus_s": None, "kerne": 0}
    if not _verfuegbar() or len(ton) < rate * 0.15:
        return ton.astype(np.float32), {**plan, **leer}
    import parselmouth
    from parselmouth.praat import call
    gefuehl_bis = gefuehl_bis or gefuehl_von
    snd = parselmouth.Sound(ton, sampling_frequency=rate)
    dauer = snd.get_total_duration()
    man = call(snd, "To Manipulation", 0.01, F0_UNTEN, F0_OBEN)
    tier = call(man, "Extract pitch tier")
    n = int(call(tier, "Get number of points"))
    punkte = [(call(tier, "Get time from index", i), call(tier, "Get value at index", i)) for i in range(1, n + 1)]
    if not punkte:
        return ton.astype(np.float32), {**plan, **leer}
    f0 = np.array([p[1] for p in punkte])
    ht = _ht(f0)
    mitte_hz = float(np.median(f0))
    mitte_ht = float(np.median(ht))
    grund_ht, oben_ht = float(np.percentile(ht, 10)), float(np.percentile(ht, 90))
    spanne_ht = max(1.0, oben_ht - grund_ht)
    kerne = silbenkerne(snd)
    fz = _fokus_zeit(kerne, text, fokus, dauer)
    st = max(0.0, min(1.5, staerke))
    satz_neu = bool(plan.get("satz_ende"))
    # 1) Grundlinie fortführen
    lage_ht = 0.0
    if plan.get("grund_ht") is not None:
        if satz_neu:
            ziel = plan.get("satz_grund_ht", plan["grund_ht"]) - NEUANSATZ_HT
        else:
            ziel = plan["grund_ht"] - DEKLINATION_HT_S * plan.get("dauer", 0.0)
        lage_ht = float(np.clip(ziel - grund_ht, -LAGE_HT, LAGE_HT))
    elif plan.get("mitte_f0"):
        lage_ht = float(np.clip(WEITER * 12 * np.log2(plan["mitte_f0"] / mitte_hz), -GRENZE_HT, GRENZE_HT))
    # 2) Spannweite einfangen
    k = 1.0
    if plan.get("spanne_ht"):
        erlaubt = plan["spanne_ht"] * SPANNE_SPIEL
        if spanne_ht > erlaubt:
            k = max(SPANNE_MIN, erlaubt / spanne_ht)
    rel_grund = grund_ht - mitte_ht     # Grundlinie bleibt beim Stauchen an ihrem Platz
    def ziel_ht(t, h):
        a = t / max(dauer, 1e-6)
        lage = gefuehl_von[0] + (gefuehl_bis[0] - gefuehl_von[0]) * a
        spann = gefuehl_von[1] + (gefuehl_bis[1] - gefuehl_von[1]) * a
        rel = h - mitte_ht
        rel_k = rel_grund + (rel - rel_grund) * k
        s = lage * st + (1 + (spann - 1) * st) * rel_k - rel
        if fz and fz[0] <= t <= fz[2] + 0.08:
            # Bogen in der Silbe: Anstieg bis kurz nach der Mitte, dann Abfall in die nächste Silbe hinein
            gipfel = fz[1] + 0.3 * (fz[2] - fz[1])
            breite = max(0.06, (fz[2] - fz[0]) / 2)
            s += AKZENT_HT * st * np.exp(-0.5 * ((t - gipfel) / breite) ** 2)
        return float(np.clip(s, -GRENZE_HT - SPANNE_HT_MAX, GRENZE_HT)) + lage_ht
    # 3) Naht: wo würde das Stück beginnen, wo endete das vorige?
    naht_ht = 0.0
    if plan.get("ende_f0"):
        anf = list(zip(punkte[:5], ht[:5]))
        start = float(np.median([h + ziel_ht(t, h) for (t, _), h in anf]))
        sprung = float(_ht(plan["ende_f0"]) - start)
        frei = NEUANSATZ_FREI_SATZ if satz_neu else NEUANSATZ_FREI
        if abs(sprung) > frei:
            naht_ht = float(np.clip(sprung - np.sign(sprung) * frei, -NAHT_HT, NAHT_HT))
    neu = []
    for (t, f), h in zip(punkte, ht):
        s = ziel_ht(t, h)
        if naht_ht and t - punkte[0][0] < NAHT_S:
            s += naht_ht * 0.5 * (1 + np.cos(np.pi * (t - punkte[0][0]) / NAHT_S))
        neu.append((t, f * 2 ** (s / 12)))
    call(tier, "Remove points between", 0, dauer)
    for t, f in neu:
        call(tier, "Add point", t, f)
    call([tier, man], "Replace pitch tier")
    # 4) Tempo halten
    silben = sum(x for _, x in silben_je_wort(text)) if text else len(kerne)
    tempo_roh = silben / max(dauer, 1e-3) if silben else None
    tempo_ziel = plan.get("tempo") or TEMPO_START
    dehn = 1.0
    if tempo_an and tempo_roh and tempo_roh < tempo_ziel * 0.9:
        dehn = float(max(TEMPO_MIN_FAKTOR, tempo_roh / (tempo_ziel * 0.95)))
    satz_ende = bool(re.search(r"[.!?…]\s*$", text or ""))
    if dehn < 1.0 or fz:
        dt = call(man, "Extract duration tier")
        call(dt, "Add point", 0.0, dehn)
        if fz:
            call(dt, "Add point", max(0.0, fz[0] - 0.01), dehn)
            call(dt, "Add point", fz[0], dehn * AKZENT_LAENGER)
            call(dt, "Add point", fz[2], dehn * AKZENT_LAENGER)
            call(dt, "Add point", min(dauer, fz[2] + 0.01), dehn)
        if satz_ende and dehn < 1.0:
            call(dt, "Add point", max(0.0, dauer - 0.35), dehn)
            call(dt, "Add point", dauer, min(1.0, dehn * SATZENDE_LAENGER))
        else:
            call(dt, "Add point", dauer, dehn)
        call([man, dt], "Replace duration tier")
    aus = call(man, "Get resynthesis (overlap-add)").values[0]
    neu_dauer = len(aus) / rate
    zeitfaktor = neu_dauer / max(dauer, 1e-6)
    # 5) Lautstärke: Fokussilbe etwas lauter, ganzes Stück auf laufende Lautstärke, Anfang weich anschließen
    zeiten = np.arange(len(aus)) / rate
    gain_db = np.zeros(len(aus))
    if fz:
        a0, a1 = fz[0] * zeitfaktor, fz[2] * zeitfaktor * AKZENT_LAENGER
        drin = (zeiten >= a0) & (zeiten <= a1)
        gain_db[drin] += AKZENT_DB * st * np.sin(np.pi * (zeiten[drin] - a0) / max(1e-3, a1 - a0))
    rms_db = lambda x: 10 * np.log10(np.mean(x ** 2) + 1e-12)
    stimm_von = lambda x: x[np.abs(x) > 0.02 * (np.max(np.abs(x)) + 1e-9)]
    if plan.get("mitte_db") is not None:
        stimm = stimm_von(aus)
        if len(stimm):
            g = float(np.clip(LAUT_WEITER * (plan["mitte_db"] - rms_db(stimm)), -8, 8))
            aus = aus * 10 ** (g / 20)
    anfang = aus[: int(0.1 * rate)]
    if plan.get("ende_db") is not None and len(anfang):
        d = float(np.clip(plan["ende_db"] - rms_db(anfang), -4, 4))
        nah = zeiten < NAHT_S
        gain_db[nah] += d * 0.5 * (1 + np.cos(np.pi * zeiten[nah] / NAHT_S))
    aus = aus * 10 ** (gain_db / 20)
    spitze = np.max(np.abs(aus)) if len(aus) else 0
    if spitze > 0.99:
        aus = aus * (0.99 / spitze)
    # neuer Plan
    neu_ht = _ht([f for _, f in neu])
    ende_f0 = float(np.median([f for _, f in neu[-8:]]))   # robust: einzelne Ausreißer am Rand zählen nicht
    stimm = stimm_von(aus)
    mitte_db = rms_db(stimm) if len(stimm) else None
    ende_db = rms_db(aus[-int(0.1 * rate):]) if len(aus) >= int(0.1 * rate) else None
    if plan.get("mitte_db") is not None and mitte_db is not None:
        mitte_db = 0.7 * plan["mitte_db"] + 0.3 * mitte_db
    g_neu = float(np.percentile(neu_ht, 10))
    sp_neu = float(np.percentile(neu_ht, 90) - g_neu)
    tempo_neu = silben / neu_dauer if silben else tempo_ziel
    info = {
        "ende_f0": round(ende_f0, 1), "ende_db": None if ende_db is None else round(float(ende_db), 2),
        "mitte_f0": round(float(np.median([f for _, f in neu])), 1),
        "mitte_db": None if mitte_db is None else round(float(mitte_db), 2),
        "grund_ht": round(g_neu, 2),
        "satz_grund_ht": round(g_neu if (satz_neu or plan.get("satz_grund_ht") is None) else plan["satz_grund_ht"], 2),
        "spanne_ht": round(sp_neu if not plan.get("spanne_ht") else 0.7 * plan["spanne_ht"] + 0.3 * sp_neu, 2),
        "tempo": round(float(np.clip(0.8 * tempo_ziel + 0.2 * tempo_neu,
                                     TEMPO_START * 0.75, TEMPO_START * 1.4)), 2),
        "dauer": round(neu_dauer, 3), "satz_ende": satz_ende,
        "lage_ht": round(lage_ht, 2), "naht_ht": round(naht_ht, 2), "stauchung": round(k, 2), "dehnung": round(dehn, 2),
        "fokus_s": None if not fz else [round(x, 3) for x in fz], "kerne": len(kerne),
    }
    return aus.astype(np.float32), info


def stille_kuerzen(ton, rate, vorne_s=0.03, hinten_s=0.05):
    """Stille am Rand eines Stücks auf ein natürliches Maß kürzen (vertonte Stücke haben oft lange Ränder)."""
    a = np.abs(ton)
    schwelle = 0.02 * (a.max() + 1e-9)
    laut = np.where(a > schwelle)[0]
    if not len(laut):
        return ton
    return ton[max(0, laut[0] - int(vorne_s * rate)): laut[-1] + int(hinten_s * rate)]


def kette(stuecke, rate, texte=None, pausen=None, gefuehl=(0.0, 1.0), staerke=1.0, formen_an=True):
    """Stücke so aneinanderreihen, wie sie live nacheinander kommen: jedes wird mit dem Endzustand des vorigen
    geformt (Lage, Lautstärke, Naht) und mit kurzer natürlicher Pause angehängt. pausen: Sekunden nach jedem Stück
    (Komma etwa 0,15, Satzende etwa 0,35)."""
    aus, zustand = [], None
    for i, t in enumerate(stuecke):
        t = stille_kuerzen(np.asarray(t, np.float32), rate)
        if formen_an:
            t = pausen_kuerzen(t, rate)
            t, zustand = formen(t, rate, (texte or [""] * len(stuecke))[i], None, gefuehl, gefuehl, zustand, staerke)
        aus.append(t)
        p = (pausen or [0.15] * len(stuecke))[i]
        aus.append(np.zeros(int(p * rate), np.float32))
    return np.concatenate(aus) if aus else np.zeros(0, np.float32)
