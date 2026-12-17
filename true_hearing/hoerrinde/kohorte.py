"""Wettbewerb der Wörter (Stufe 4) mit Vorhersage von oben (Stufe 5).

Wie im Gehirn (Kohorten-Modell, Marslen-Wilson; TRACE, McClelland und Elman): mit dem ersten Laut werden alle Wörter
wach, die so anfangen, häufige stärker. Jeder weitere Laut schwächt die unpassenden. Ein abweichender Laut schließt ein
Wort NICHT aus, er schwächt es nur, und zwar weniger, wenn der gehörte Laut ähnliche Merkmale hat (b statt p kostet
wenig, b statt s viel). So überstehen Wörter Verhörer, Nuscheln und Lärm. Der Satzzusammenhang (Sprachzentren, hier das
Sprachmodell oder gelernte Wortfolgen) macht erwartete Wörter schon vorher wach.

Versuch 17.12. (forschung/woerter-gehirntreu/kohorte.py): mit Vorhersage 63 % der Wörter vor ihrem Ende sicher
(ohne 39 %); bei 10 % verhörten Lauten tolerant 88 % richtig, streng nur 54 %.
"""
import math
import re
from collections import Counter, defaultdict

import numpy as np

from .laute import LAUTE, aussprache, merkmale

_MK = {l: np.array(merkmale(l)) for l in LAUTE}


def ersatz_kosten(a, b):
    """Kosten, wenn statt a der Laut b gehört wurde: 0 gleich, sonst nach Zahl verschiedener Merkmale (0,3 bis 1)."""
    if a == b:
        return 0.0
    d = float(np.abs(_MK[a] - _MK[b]).sum())
    return min(1.0, 0.25 + 0.12 * d)


_KOSTEN = {(a, b): ersatz_kosten(a, b) for a in LAUTE for b in LAUTE}
_NR = {l: i + 1 for i, l in enumerate(LAUTE)}                 # 0 = kein Laut (Auffüllen)
_K = np.full((len(LAUTE) + 1, len(LAUTE) + 1), 9.0)
for (_a, _b), _c in _KOSTEN.items():
    _K[_NR[_a], _NR[_b]] = _c
LUECKE = 0.8                                                   # Laut ausgelassen oder zu viel gehört


def ausrichten(gehoert, woerter, anfang=False):
    """Gewichteter Abstand der gehörten Laute zu vielen Wörtern auf einmal (Ersetzen nach Merkmalen, Lücke 0,8).
    woerter: (Anzahl, Länge) Lautnummern, 0 aufgefüllt. anfang: das Wort läuft noch, nur sein Anfang zählt."""
    W = np.asarray(woerter)
    C, M = W.shape
    laenge = (W > 0).sum(1)
    g = [_NR[x] for x in gehoert]
    d = np.tile(np.arange(M + 1) * LUECKE, (C, 1))
    for i, gi in enumerate(g, 1):
        neu = np.empty_like(d)
        neu[:, 0] = i * LUECKE
        ersatz = _K[W, gi]
        for j in range(1, M + 1):
            neu[:, j] = np.minimum(np.minimum(d[:, j] + LUECKE, neu[:, j - 1] + LUECKE), d[:, j - 1] + ersatz[:, j - 1])
        d = neu
    if anfang:
        # bestes Ende irgendwo im Wort (Rest folgt noch), aber nicht hinter dem Wortende
        maske = np.arange(M + 1)[None, :] <= laenge[:, None]
        return np.where(maske, d, 99.0).min(1)
    return d[np.arange(C), laenge]


class Wortschatz:
    """Bekannte Wörter mit Aussprache und Häufigkeit; lernt Wortfolgen (wie häufig folgt b auf a)."""

    def __init__(self, woerter=None):
        self.haeufig = Counter()
        self.aussprache = {}
        self.folge = defaultdict(Counter)
        self.nach_anfang = defaultdict(set)              # erster Laut -> Wörter (schneller Zugriff)
        for w, n in (woerter or {}).items():
            self.dazu(w, n)

    def dazu(self, wort, n=1.0):
        w = wort.lower()
        if w not in self.aussprache:
            a = aussprache(w)
            if not a:
                return
            self.aussprache[w] = tuple(a)
            self.nach_anfang[a[0]].add(w)
        self.haeufig[w] += n

    def neues_wort(self, laute, name=None, n=1.0):
        """Ein nie gehörtes Wort als Lautfolge festhalten (schnelles Lernen nach einmal Hören, wie bei Kindern:
        "fast mapping", Carey 1978). Ohne Schreibweise heißt es nach seinen Lauten, z. B. "~k a r a f e"."""
        name = name or "~" + " ".join(laute)
        if name not in self.aussprache:
            self.aussprache[name] = tuple(laute)
            self.nach_anfang[laute[0]].add(name)
        self.haeufig[name] += n
        return name

    def saetze_lernen(self, text, gewicht=1.0):
        """Wortfolgen aus Text lernen (z. B. Lukas' Nachrichten): macht im Gespräch Erwartetes stärker."""
        for satz in re.split(r"[.!?\n]+", text):
            ws = [w.lower() for w in re.findall(r"[A-Za-zÄÖÜäöüß]+", satz)]
            for a, b in zip(["<s>"] + ws, ws):
                self.dazu(b, gewicht)
                self.folge[a][b] += gewicht

    def vorwissen(self, wort, vorher=None, erwartet=None):
        """Wie wach ist das Wort schon, bevor es gehört wird? Häufigkeit, Wortfolge, Erwartung von oben."""
        gesamt = sum(self.haeufig.values()) or 1
        p = (self.haeufig[wort] + 0.5) / gesamt
        if vorher is not None and self.folge.get(vorher):
            f = self.folge[vorher]
            n = sum(f.values())
            p = 0.6 * (f[wort] / n) * (n / (n + 5)) + (1 - 0.6 * n / (n + 5)) * p
        if erwartet and wort in erwartet:
            p = 0.5 * erwartet[wort] + 0.5 * p                # Vorhersage aus dem Satzzusammenhang (Sprachmodell)
        return p


class Kohorte:
    """Ein Wort hören: Laute kommen nach und nach, die Kandidaten werden laufend neu gewichtet."""

    def __init__(self, wortschatz, schaerfe=4.0, max_kandidaten=3000):
        self.ws, self.schaerfe, self.max = wortschatz, schaerfe, max_kandidaten
        self._stand = None

    def _index(self):
        """Wortschatz als Tafeln (neu, wenn er gewachsen ist): Wörter, Lautnummern, Häufigkeit, Gruppen je Anfang."""
        if self._stand == (len(self.ws.aussprache), sum(self.ws.haeufig.values())):
            return
        self.woerter = list(self.ws.aussprache)
        self.nr = {w: i for i, w in enumerate(self.woerter)}
        M = max(len(a) for a in self.ws.aussprache.values())
        self.W = np.zeros((len(self.woerter), M), np.int64)
        for i, w in enumerate(self.woerter):
            a = self.ws.aussprache[w]
            self.W[i, :len(a)] = [_NR[x] for x in a]
        self.laenge = (self.W > 0).sum(1)
        h = np.array([self.ws.haeufig[w] for w in self.woerter], float)
        self.log_p = np.log((h + 0.5) / (h.sum() or 1))
        self.reihe = np.argsort(-h)                                 # häufige zuerst
        self.gruppe = {}
        for l in LAUTE:
            ahnlich = [_NR[x] for x in LAUTE if _KOSTEN[(x, l)] <= 0.4]
            idx = np.nonzero(np.isin(self.W[:, 0], ahnlich))[0]
            idx = idx[np.argsort(-h[idx])][:self.max]
            self.gruppe[l] = idx
        self._stand = (len(self.ws.aussprache), sum(self.ws.haeufig.values()))

    def bewerten(self, gehoert, fertig, vorher=None, erwartet=None, oben=5, abweichung=False):
        """gehoert: Laute bisher; fertig: Wortgrenze schon gehört. -> [(wort, sicherheit)] beste zuerst.
        abweichung: zusätzlich, wie schlecht selbst das beste Wort passt (je Laut, 0 = genau)."""
        r = self._bewerten(gehoert, fertig, vorher, erwartet, oben)
        return r if not abweichung else (r, self._abw)

    def _bewerten(self, gehoert, fertig, vorher, erwartet, oben):
        self._abw = 9.0
        if not gehoert:
            return []
        self._index()
        idx = self.gruppe.get(gehoert[0], np.zeros(0, int))
        extra = [self.nr[w] for w in (erwartet or {}) if w in self.nr]
        if vorher is not None and self.ws.folge.get(vorher):
            extra += [self.nr[w] for w in self.ws.folge[vorher] if w in self.nr]
        if extra:
            idx = np.unique(np.concatenate([idx, np.array(extra, int)]))
        L = self.laenge[idx]
        idx = idx[(np.abs(L - len(gehoert)) <= 3) if fertig else (L >= len(gehoert))]
        if len(idx) == 0:
            return []
        W = self.W[idx][:, :int(self.laenge[idx].max())]
        k = ausrichten(gehoert, W, anfang=not fertig)
        lp = self.log_p[idx].copy()
        # Wortfolge und Erwartung von oben (Sprachzentren): nur die betroffenen Wörter anheben
        f = self.ws.folge.get(vorher) if vorher is not None else None
        if f or erwartet:
            for r, i in enumerate(idx):
                w = self.woerter[i]
                if (f and w in f) or (erwartet and w in erwartet):
                    lp[r] = math.log(self.ws.vorwissen(w, vorher, erwartet))
        punkte = lp - self.schaerfe * k
        beste = np.argsort(-punkte)[:oben]
        self._abw = float(k[beste[0]]) / max(1, len(gehoert))
        z = np.exp(punkte - punkte.max()).sum()
        return [(self.woerter[idx[r]], float(np.exp(punkte[r] - punkte.max()) / z)) for r in beste]
