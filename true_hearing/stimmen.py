"""Wer spricht? Stimmen am Klang erkennen und auseinanderhalten.

Im Gehirn: Die Stimmfelder entlang der oberen Schläfenfurche (vor allem rechts) erkennen schon nach etwa 0,16 s,
dass eine Stimme spricht, und wer es ist (Belin u. a. 2000). Mit nur einem Ohr bzw. Mikrofon fehlt die Richtung;
dann trennt das Gehirn Sprecher an Tonhöhe und Klangfarbe und daran, wie die Stimme weiterläuft (Bregman 1990).
Vertraute Stimmen erkennt es schneller und kann sie im Lärm besser verfolgen (Johnsrude u. a. 2013).

Nachbau: ein kleines Stimmabdruck-Modell (WeSpeaker ResNet34, etwa 26 MB, ONNX, Prozessor) macht aus jeder
Phrase einen Abdruck (256 Zahlen). Er wird mit den gelernten Stimmen verglichen (Lukas, bekannte Personen, Anima
selbst). Passt keine, entsteht "unbekannt_1", "unbekannt_2" ... für die Dauer der Sitzung; sagt jemand, wer es war,
wird daraus eine bekannte Stimme. Gelernte Stimmen liegen in laufzeit/stimmen/ (nie auf GitHub).
"""
import glob
import json
import os
import threading

import numpy as np

RATE = 16000
# Gemessen 15.12. (PC, WeSpeaker ResNet34, je Phrase 1-4 s): gleiche Person 0,69-0,81 (im Rauschen ab 0,55),
# andere Frau gegen sie 0,52-0,62. EmoDB (10 Sprecher, gefühlvoll gesprochen, versuche/norm_stimme.py): gleiche
# Person im Mittel nur 0,58 (jede zehnte unter 0,42), andere 0,12 (neun von zehn unter 0,30): eine aufgeregte oder
# traurige Stimme klingt deutlich anders. Darum: ab 0,68 sicher, 0,45-0,68 nur Vermutung ("sicher": False), und die
# Wahrscheinlichkeit mit Vorwissen entscheidet die knappen Fälle.
SCHWELLE_SICHER = 0.68              # Ähnlichkeit (Kosinus), ab der eine Stimme sicher dieselbe Person ist
SCHWELLE_BEKANNT = 0.45             # darunter nie diese Person; dazwischen nur Vermutung
SCHWELLE_UNBEKANNT = 0.68           # unbekannte Stimmen zusammenfassen
STEIL = 25.0                        # wie stark Ähnlichkeit in Wahrscheinlichkeit umschlägt
UNBEKANNT_WERT = 0.5                # Ähnlichkeit, bei der "jemand Neues" und "diese Person" gleich wahrscheinlich sind
WAHRSCHEINLICH_SICHER = 0.7         # darunter: zwei Personen kommen in Frage, nachfragen lohnt


def _mel(n_mels=80, n_fft=512, rate=RATE, fmin=20.0, fmax=None):
    fmax = fmax or rate / 2
    mel = lambda f: 1127.0 * np.log(1 + f / 700.0)
    punkte = np.linspace(mel(fmin), mel(fmax), n_mels + 2)
    freq = np.arange(n_fft // 2 + 1) * rate / n_fft
    m = mel(freq)
    w = np.zeros((n_mels, len(freq)), np.float32)
    for i in range(n_mels):
        lo, mi, hi = punkte[i:i + 3]
        w[i] = np.clip(np.minimum((m - lo) / (mi - lo), (hi - m) / (hi - mi)), 0, None)
    return w


_MEL = _mel()


def fbank(x, rate=RATE):
    """Mel-Filterbank wie Kaldi (25 ms Fenster, 10 ms Schritt, 80 Bänder, Povey-Fenster), Mittelwert abgezogen."""
    x = np.asarray(x, np.float32) * 32768.0
    lang, schritt = int(0.025 * rate), int(0.010 * rate)
    if len(x) < lang:
        return np.zeros((0, 80), np.float32)
    n = 1 + (len(x) - lang) // schritt
    idx = np.arange(lang)[None, :] + schritt * np.arange(n)[:, None]
    f = x[idx]
    f = f - f.mean(1, keepdims=True)
    f = np.concatenate([f[:, :1], f[:, 1:] - 0.97 * f[:, :-1]], 1)
    fenster = (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(lang) / (lang - 1))) ** 0.85
    spek = np.abs(np.fft.rfft(f * fenster, 512)) ** 2
    m = np.log(np.maximum(spek @ _MEL.T, 1.1920929e-07))
    return (m - m.mean(0, keepdims=True)).astype(np.float32)


class Abdruck:
    """Stimmabdruck-Modell (ONNX). pfad: Datei .onnx; ohne Datei liefert es None."""

    def __init__(self, pfad=None):
        self.pfad = pfad or os.environ.get("TRUE_HEARING_STIMMABDRUCK", "")
        self.sitzung = None
        self.sperre = threading.Lock()

    def verfuegbar(self):
        if not self.pfad or not os.path.exists(self.pfad):
            return False
        try:
            import onnxruntime  # noqa: F401
            return True
        except ImportError:
            return False

    def __call__(self, ton, rate=RATE):
        if len(ton) < rate * 0.6 or not self.verfuegbar():
            return None
        with self.sperre:
            if self.sitzung is None:
                import onnxruntime as ort
                opt = ort.SessionOptions()
                opt.intra_op_num_threads = 1
                opt.inter_op_num_threads = 1
                self.sitzung = ort.InferenceSession(self.pfad, opt, providers=["CPUExecutionProvider"])
            feat = fbank(ton[: rate * 15], rate)[None]
            name = self.sitzung.get_inputs()[0].name
            v = self.sitzung.run(None, {name: feat})[0].reshape(-1).astype(np.float32)
        return v / (np.linalg.norm(v) + 1e-9)


class Stimmen:
    """Gelernte Stimmen (dauerhaft, je Person ein Mittel-Abdruck) und unbekannte Stimmen der Sitzung."""

    def __init__(self, ordner=None):
        self.ordner = ordner
        self.bekannt = {}                   # name -> (abdruck, anzahl)
        self.unbekannt = []                 # [abdruck, anzahl]
        self.sperre = threading.Lock()
        if ordner:
            for p in glob.glob(os.path.join(ordner, "*.json")):
                try:
                    with open(p, encoding="utf-8") as f:
                        d = json.load(f)
                    self.bekannt[d["name"]] = (np.asarray(d["abdruck"], np.float32), int(d.get("anzahl", 1)))
                except (OSError, ValueError, KeyError):
                    continue

    @staticmethod
    def sicher(name, wert):
        """Ist die Zuordnung sicher? Unbekannte gelten als sicher unbekannt, wenn niemand Bekanntes nahe kommt."""
        if name is None:
            return False
        if name.startswith("unbekannt_"):
            return True
        return wert >= SCHWELLE_SICHER

    def erkennen(self, v):
        """-> (name, aehnlichkeit). name: bekannte Person, "unbekannt_k" oder None ohne Abdruck.
        Zwischen SCHWELLE_BEKANNT und SCHWELLE_SICHER ist name nur eine Vermutung (siehe sicher())."""
        if v is None:
            return None, 0.0
        with self.sperre:
            best, wert = None, -1.0
            for name, (a, _) in self.bekannt.items():
                s = float(a @ v)
                if s > wert:
                    best, wert = name, s
            if best is not None and wert >= SCHWELLE_BEKANNT:
                return best, round(wert, 3)
            for k, (a, n) in enumerate(self.unbekannt):
                s = float(a @ v)
                if s >= SCHWELLE_UNBEKANNT:
                    neu = a * n + v
                    self.unbekannt[k] = [neu / np.linalg.norm(neu), n + 1]
                    return f"unbekannt_{k + 1}", round(s, 3)
            self.unbekannt.append([v, 1])
            return f"unbekannt_{len(self.unbekannt)}", round(max(wert, 0.0), 3)

    def wahrscheinlichkeiten(self, v, vorwissen=None):
        """Mit welcher Wahrscheinlichkeit ist es welche Person? -> {name: p}, Summe 1, absteigend.
        Klang (Ähnlichkeit) und Vorwissen (wer war gerade da, mit wem redet Anima) werden verrechnet wie im Gehirn:
        Erwartung mal Sinneseindruck (Bayes). "unbekannt" steht für eine Stimme, die noch nicht bekannt ist.
        Steilheit: 0,15 Ähnlichkeit Unterschied = Faktor 40."""
        if v is None:
            return {}
        vorwissen = vorwissen or {}
        with self.sperre:
            werte = {n: float(a @ v) for n, (a, _) in self.bekannt.items()}
            for k, (a, _) in enumerate(self.unbekannt):
                werte[f"unbekannt_{k + 1}"] = float(a @ v)
        werte["unbekannt"] = UNBEKANNT_WERT
        oben = max(werte.values())
        roh = {n: vorwissen.get(n, 1.0) * np.exp(STEIL * (w - oben)) for n, w in werte.items()}
        summe = sum(roh.values())
        return dict(sorted(((n, round(float(r / summe), 3)) for n, r in roh.items()), key=lambda x: -x[1]))

    def anlernen(self, name, v):
        """Stimme dieser Person dazulernen (Mittel über alle Beispiele) und speichern."""
        if v is None or not name:
            return False
        name = "".join(c for c in name.lower() if c.isalnum() or c in "_-")[:40]
        with self.sperre:
            a, n = self.bekannt.get(name, (np.zeros_like(v), 0))
            neu = a * n + v
            self.bekannt[name] = (neu / (np.linalg.norm(neu) + 1e-9), n + 1)
            if self.ordner:
                os.makedirs(self.ordner, exist_ok=True)
                with open(os.path.join(self.ordner, name + ".json"), "w", encoding="utf-8") as f:
                    json.dump({"name": name, "anzahl": n + 1, "abdruck": self.bekannt[name][0].round(5).tolist()}, f)
        return True

    def anzahl(self, name):
        """Wie oft wurde diese Stimme schon gehört (bekannt: Lernbeispiele, unbekannt: Stücke in der Sitzung)?"""
        with self.sperre:
            if name in self.bekannt:
                return self.bekannt[name][1]
            if name.startswith("unbekannt_"):
                k = int(name.split("_")[1]) - 1
                return self.unbekannt[k][1] if 0 <= k < len(self.unbekannt) else 0
        return 0

    def namen(self):
        return {n: c for n, (_, c) in self.bekannt.items()}
