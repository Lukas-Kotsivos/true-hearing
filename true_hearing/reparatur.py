"""Versprecher und Selbstkorrekturen des Sprechers verstehen ("am Montag, äh, Dienstag").

Wie Menschen das machen:
  - Eine Selbstkorrektur hat vier Teile (Levelt 1983): das falsche Stück (Reparandum), die Abbruchstelle, ein
    Korrekturwort ("äh", "nein", "ich meine") und die Korrektur. Der Neustart setzt meist an einer Satzteil-Grenze an;
    oft wird das erste Wort wiederholt ("am Montag, äh, am Dienstag"). Daran richtet der Hörer beides aus.
  - Das falsche Stück wird nicht gelöscht. Es bleibt im Kopf und wirkt nach (Ferreira und Bailey 2004); der Hörer
    sagt sogar voraus, welche Art Wort als Korrektur kommt (Lowder und Ferreira 2016: Montag -> ein Wochentag).
  - "Äh" allein ist meist kein Fehler, sondern eine Verzögerung; das nächste Wort wird dann aufmerksamer gehört
    (Corley u. a. 2007). Darum: "äh" nur dann als Korrektur werten, wenn davor und danach Wörter derselben Art stehen
    oder der Anfang wiederholt wird.

Nachbau: aus dem wörtlichen Text werden eine bereinigte Fassung und eine Liste der Korrekturen gebaut. Der wörtliche
Text bleibt erhalten (der Fehler kann etwas bedeuten); der Planer liest die bereinigte Fassung und sieht die Korrektur.
Grenzen: Die Länge des falschen Stücks wird nur über Wiederholung oder Wortart geschätzt, sonst ein Wort.
"""
import re

FUELLER = {"äh", "ähm", "öhm", "öh", "ehm", "äähm", "ääh", "hm", "hmm", "em", "ähh"}
KORREKTUR_EIN = {"nein", "nee", "sorry", "quatsch", "pardon", "beziehungsweise", "bzw"}
KORREKTUR_MEHR = [("ich", "meine"), ("ich", "mein"), ("besser", "gesagt"), ("oder", "besser"), ("ich", "meinte"),
                  ("also", "nein"), ("nein", "ich", "meine"), ("äh", "nein"), ("ähm", "nein"), ("äh", "ich", "meine")]
WOCHENTAGE = {"montag", "dienstag", "mittwoch", "donnerstag", "freitag", "samstag", "sonntag"}
MONATE = {"januar", "februar", "märz", "april", "mai", "juni", "juli", "august", "september", "oktober", "november",
          "dezember"}
ZAHLWOERTER = {"null", "eins", "ein", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun", "zehn", "elf",
               "zwölf", "zwanzig", "dreißig", "vierzig", "fünfzig", "sechzig", "siebzig", "achtzig", "neunzig",
               "hundert", "tausend", "halb", "viertel"}
FUNKTION = {"der", "die", "das", "den", "dem", "des", "ein", "eine", "einen", "einem", "einer", "an", "am", "auf", "in",
            "im", "nach", "zu", "zum", "zur", "bei", "beim", "mit", "von", "vom", "für", "mein", "meine", "meinen", "dein",
            "deine", "deinen", "sein", "seine", "ihr", "ihre", "unser", "unsere"}
DOPPELT_ERLAUBT = {"der", "die", "das", "den", "dem", "des"}     # "die, die ich meine" ist richtig
PRONOMEN = {"ich", "du", "er", "wir", "ihr", "man"}
ZEITWOERTER = {"heute", "gestern", "vorgestern", "morgen", "übermorgen", "früh", "spät", "abends", "morgens",
               "mittags", "nachts"}


def _kern(w):
    return w.strip(".,!?;:\"'()…").lower()


def _art(w):
    """Grobe Wortart wie der Hörer sie vorhersagt: Wochentag, Monat, Zahl, Zeitwort, Name/Hauptwort, Sonstiges."""
    k = _kern(w)
    roh = w.strip(".,!?;:\"'()…")
    if k in WOCHENTAGE:
        return "wochentag"
    if k in MONATE:
        return "monat"
    if k in ZAHLWOERTER or re.fullmatch(r"\d+([.,:]\d+)?", k) or re.fullmatch(r"\w+zig", k):
        return "zahl"
    if k in ZEITWOERTER:
        return "zeit"
    if roh[:1].isupper():
        return "gross"
    return "klein"


def _korrekturwort(woerter, i):
    """Länge des Korrekturworts ab Stelle i (0 = keins). Mehrwortige zuerst."""
    for folge in sorted(KORREKTUR_MEHR, key=len, reverse=True):
        n = len(folge)
        if tuple(_kern(w) for w in woerter[i:i + n]) == folge:
            return n
    if _kern(woerter[i]) in KORREKTUR_EIN:
        return 1
    return 0


def bereinigen(text):
    """-> (bereinigt, korrekturen, fueller). korrekturen: [{"von", "zu", "art"}] mit art korrektur/wiederholung/abbruch."""
    woerter = (text or "").split()
    if not woerter:
        return text or "", [], 0
    raus = [False] * len(woerter)
    korrekturen, fueller = [], 0
    satzanfang = 0
    i = 0
    while i < len(woerter):
        w, k = woerter[i], _kern(woerter[i])
        if i > 0 and woerter[i - 1].rstrip().endswith((".", "!", "?")):
            satzanfang = i
        # abgebrochenes Wort ("Tho-", "Ham-"): Abbruchstelle; das Bruchstück gehört zum falschen Stück
        abbruch = w.rstrip(",").endswith("-") and i + 1 < len(woerter)
        n_korr = _korrekturwort(woerter, i) if i > satzanfang and not abbruch else 0
        ist_fueller = k in FUELLER and not abbruch
        if ist_fueller:
            fueller += 1
        if (n_korr or ist_fueller or abbruch) and i + max(n_korr, 1) < len(woerter):
            j = i + max(n_korr, 1)
            while j < len(woerter) and _kern(woerter[j]) in FUELLER:    # "äh, ähm"
                j += 1
            if j >= len(woerter):
                break
            vorne = [x for x in range(satzanfang, i + (1 if abbruch else 0))
                     if not raus[x] and _kern(woerter[x]) not in FUELLER]
            # 1. Neustart mit Wiederholung: das erste Korrekturwort steht kurz davor ("am Montag, äh, am Dienstag")
            start = None
            for x in reversed(vorne[-6:]):
                if _kern(woerter[x]) == _kern(woerter[j]) and _kern(woerter[x]) and x != i:
                    start = x
                    break
            # 2. gleiche Wortart davor und danach (Montag/Dienstag, zwanzig/dreißig, Anna/Lisa)
            if start is None and abbruch:
                start = i                                          # nur das Bruchstück
            if start is None and vorne:
                a, b = _art(woerter[vorne[-1]]), _art(woerter[j])
                if b == "klein" and _kern(woerter[j]) in FUNKTION and j + 1 < len(woerter):
                    b = _art(woerter[j + 1])                       # "den Kleber": Art des Hauptworts zählt
                if a == b and a != "klein":
                    start = vorne[-1]
                elif n_korr and a != "klein" and b != "klein":
                    start = vorne[-1]
                if start is not None and n_korr and len(vorne) > 1 and _kern(woerter[vorne[-2]]) in FUNKTION \
                        and _kern(woerter[j]) in FUNKTION:
                    start = vorne[-2]                              # "die Schere, quatsch, den Kleber"
            if start is not None:
                von = [woerter[x] for x in range(start, i + (1 if abbruch else 0)) if not raus[x]]
                # Korrektur gleich lang wie das falsche Stück (mindestens ein Wort)
                zu = woerter[j:j + max(1, len(von))]
                for x in range(start, j):
                    raus[x] = True
                gleich = [_kern(v) for v in von] == [_kern(z) for z in zu]
                art = "abbruch" if abbruch else "wiederholung" if gleich else "korrektur"
                korrekturen.append({"von": " ".join(v.strip(",-") for v in von),
                                    "zu": " ".join(z.strip(".,!?") for z in zu), "art": art})
                i = j
                continue
            if ist_fueller:
                raus[i] = True                                    # bloßes Zögern: in der Bereinigung weglassen
                if i > 0 and woerter[i - 1].endswith(",") and woerter[i].endswith(","):
                    woerter[i - 1] = woerter[i - 1][:-1]           # "war, äh, gestern" -> "war gestern"
            i += 1
            continue
        # direkte Wiederholung ohne Komma dazwischen ("ich ich", "die die rote"): Stottern
        if i + 1 < len(woerter) and k and k == _kern(woerter[i + 1]) and \
                ((not w.endswith(",") and k not in DOPPELT_ERLAUBT) or k in PRONOMEN):
            raus[i] = True
            korrekturen.append({"von": w.strip(","), "zu": woerter[i + 1].strip(".,!?"), "art": "wiederholung"})
        i += 1
    # Ergebnis: Kommas am Ende eines falschen Stücks nicht in die Korrektur übernehmen
    teile = [w for w, r in zip(woerter, raus) if not r]
    bereinigt = " ".join(teile)
    bereinigt = re.sub(r",\s*,", ",", bereinigt)
    bereinigt = re.sub(r"^\s*,\s*", "", bereinigt)
    if bereinigt and text and text[0].isupper() and bereinigt[0].islower():
        bereinigt = bereinigt[0].upper() + bereinigt[1:]
    return bereinigt, korrekturen, fueller
