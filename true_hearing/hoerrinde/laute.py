"""Laute des Deutschen und ihre Merkmale, wie die obere Schläfenwindung sie trennt.

Nervengruppen der Hörrinde antworten nicht auf ganze Laute, sondern auf Merkmale: wie der Laut gebildet wird
(Verschluss, Reibung, Nase, fließend, Vokal), wo (Lippen, Zahndamm, Gaumen, Rachen), ob die Stimme mitschwingt, und bei
Vokalen Zungenhöhe und -lage (Mesgarani und Kollegen 2014, Science). Ein Laut ist hier ein Bündel solcher Merkmale.

Die Aussprache entsteht aus der Schrift mit Regeln (kein fremdes Aussprache-Programm nötig). Grob, aber gleich für
Lernen und Erkennen: Fehler der Regeln lernt die Hörrinde mit.
"""
import re

# Laut -> Merkmale
MERKMALE = ["verschluss", "reibung", "nase", "fliessend", "vokal", "lippen", "zahndamm", "gaumen", "rachen",
            "stimmhaft", "hoch", "tief", "vorne", "hinten", "rund", "lang"]
_L = {
    # Verschlusslaute
    "p": "verschluss lippen", "b": "verschluss lippen stimmhaft", "t": "verschluss zahndamm",
    "d": "verschluss zahndamm stimmhaft", "k": "verschluss gaumen", "g": "verschluss gaumen stimmhaft",
    # Reibelaute
    "f": "reibung lippen", "v": "reibung lippen stimmhaft", "s": "reibung zahndamm", "z": "reibung zahndamm stimmhaft",
    "S": "reibung zahndamm gaumen", "C": "reibung gaumen vorne", "x": "reibung gaumen hinten", "h": "reibung rachen",
    "j": "reibung gaumen vorne stimmhaft",
    # Nasen- und Fließlaute
    "m": "nase lippen stimmhaft", "n": "nase zahndamm stimmhaft", "N": "nase gaumen stimmhaft",
    "l": "fliessend zahndamm stimmhaft", "r": "fliessend rachen stimmhaft",
    # Vokale (lang mit ":")
    "i": "vokal stimmhaft hoch vorne", "i:": "vokal stimmhaft hoch vorne lang",
    "y": "vokal stimmhaft hoch vorne rund", "y:": "vokal stimmhaft hoch vorne rund lang",
    "u": "vokal stimmhaft hoch hinten rund", "u:": "vokal stimmhaft hoch hinten rund lang",
    "e": "vokal stimmhaft vorne", "e:": "vokal stimmhaft vorne lang",
    "2": "vokal stimmhaft vorne rund", "2:": "vokal stimmhaft vorne rund lang",
    "o": "vokal stimmhaft hinten rund", "o:": "vokal stimmhaft hinten rund lang",
    "@": "vokal stimmhaft", "6": "vokal stimmhaft tief",
    "a": "vokal stimmhaft tief", "a:": "vokal stimmhaft tief lang",
    "aI": "vokal stimmhaft tief vorne", "aU": "vokal stimmhaft tief hinten rund", "OY": "vokal stimmhaft hinten rund vorne",
}
LAUTE = sorted(_L)
GRENZE = "|"                                   # Wortgrenze: eigenes Ereignis der Hörrinde (Zurücksetzen am Wortende)
ZEICHEN = ["_"] + LAUTE + [GRENZE]             # "_" = nichts Neues (leer)
NR = {z: i for i, z in enumerate(ZEICHEN)}


def merkmale(laut):
    """Merkmal-Vektor (0/1) eines Lauts in der Reihenfolge MERKMALE."""
    m = set(_L.get(laut, "").split())
    return [1.0 if k in m else 0.0 for k in MERKMALE]


_VOK = "aeiouyäöü"
_REGELN = [  # (Schrift, Laut(e)), längere zuerst
    ("tsch", "t S"), ("sch", "S"), ("chs", "k s"), ("ch", "CH"), ("ck", "k"), ("qu", "k v"), ("ph", "f"),
    ("ie", "i:"), ("ei", "aI"), ("ai", "aI"), ("ey", "aI"), ("eu", "OY"), ("äu", "OY"), ("au", "aU"),
    ("aa", "a:"), ("ee", "e:"), ("oo", "o:"), ("ah", "a:"), ("eh", "e:"), ("ih", "i:"), ("oh", "o:"), ("uh", "u:"),
    ("äh", "e:"), ("öh", "2:"), ("üh", "y:"),
    ("ng", "N"), ("nk", "N k"), ("pf", "p f"), ("tz", "t s"), ("ß", "s"), ("ss", "s"), ("th", "t"), ("dt", "t"),
    ("z", "t s"), ("x", "k s"), ("w", "v"), ("v", "f"), ("j", "j"), ("c", "k"),
    ("ä", "e"), ("ö", "2"), ("ü", "y"), ("y", "y"),
    ("a", "a"), ("e", "e"), ("i", "i"), ("o", "o"), ("u", "u"),
    ("b", "b"), ("d", "d"), ("f", "f"), ("g", "g"), ("h", "h"), ("k", "k"), ("l", "l"), ("m", "m"), ("n", "n"),
    ("p", "p"), ("r", "r"), ("s", "s"), ("t", "t"),
]
_REGELN.sort(key=lambda r: -len(r[0]))


def aussprache(wort):
    """Grobe Aussprache eines deutschen Worts als Liste von Lauten."""
    w = re.sub(r"[^a-zäöüß]", "", wort.lower())
    out, i = [], 0
    while i < len(w):
        for a, b in _REGELN:
            if w.startswith(a, i):
                if len(a) == 1 and a not in _VOK and i + 1 < len(w) and w[i + 1] == a:
                    i += 1                                             # Doppelkonsonant = ein Laut
                if a == "s" and i == 0 and len(w) > 1 and w[1] in "pt":
                    b = "S"                                            # sp, st am Wortanfang
                if a == "s" and i + 1 < len(w) and w[i + 1] in _VOK and (i == 0 or w[i - 1] in _VOK + "lnmr"):
                    b = "z"                                            # stimmhaftes s vor Vokal
                if a == "h" and out and out[-1] in _L and "vokal" in _L[out[-1]]:
                    i += 1                                             # Dehnungs-h
                    break
                out += b.split()
                i += len(a)
                break
        else:
            i += 1
    # ch: nach a, o, u, au hinten (x), sonst vorne (C)
    for k, l in enumerate(out):
        if l == "CH":
            out[k] = "x" if k > 0 and out[k - 1] in ("a", "a:", "o", "o:", "u", "u:", "aU") else "C"
    # Endungen: -er -> 6, unbetontes -e/-en -> @
    if len(out) > 2 and out[-1] == "r" and out[-2] == "e":
        out[-2:] = ["6"]
    elif len(out) > 2 and out[-1] == "e":
        out[-1] = "@"
    elif len(out) > 3 and out[-2:] == ["e", "n"]:
        out[-2] = "@"
    # Auslautverhärtung
    if out and out[-1] in ("b", "d", "g", "v", "z"):
        out[-1] = {"b": "p", "d": "t", "g": "k", "v": "f", "z": "s"}[out[-1]]
    return [l for l in out if l in _L]


def satz_zu_zeichen(text):
    """Text -> Lautfolge mit Wortgrenzen, als Zeichen-Nummern für das Lernen."""
    folge = []
    for w in re.findall(r"[A-Za-zÄÖÜäöüß]+", text):
        a = aussprache(w)
        if a:
            folge += [NR[l] for l in a] + [NR[GRENZE]]
    return folge
