"""Obere Schläfenwindung: aus der Schnecke werden Lautmerkmale und Laute (Stufen 1 und 2 der Hörrinde).

Aufbau wie im Gehirn:
- Eingang: Hüllkurven der 64 Schneckenorte (100 je Sekunde, gestaucht wie der Hörnerv) und eine Neueinsatz-Spur
  (steigt der Pegel an einem Ort, feuern Einsatz-Neurone; Hamilton und Kollegen 2018).
- Primäre Hörrinde: kurze Klangmuster über Tonhöhe und Zeit (rezeptive Felder von etwa 50 bis 100 ms), hier als zwei
  Faltungsschichten, die nur in die Vergangenheit schauen.
- Obere Schläfenwindung: Nervengruppen, die einander rückwirkend erregen und so etwa 300 ms festhalten (Gwilliams 2022:
  mehrere Laute gleichzeitig im Gehirn), hier als rückgekoppelte Schicht.
- Ausgänge: 16 Lautmerkmale (Verschluss, Reibung, Nase, ... ; Mesgarani 2014), daraus und aus dem Zusammenhang die
  Laute und ein Wortgrenzen-Ereignis (Zurücksetzen am Wortende; Zhang und Kollegen 2025).
Gelernt wird, wie ein Kind: aus gehörten Sätzen mit bekanntem Wortlaut, ohne dass jemand sagt, wann welcher Laut kam.
"""
import numpy as np

from ..ohr import Schnecke
from .laute import MERKMALE, ZEICHEN, LAUTE, merkmale

TAKT = 100                      # Merkmale je Sekunde (10 ms), wie die Auflösung der Hörrinde für Laute


def huellen_log(ton, rate=16000, schnecke=None):
    """Schwingung -> gestauchte Hüllen je Schneckenort, 100 je Sekunde: (64, Zeit), logarithmisch."""
    s = schnecke or Schnecke(rate=rate)
    hz = s(np.asarray(ton, np.float32))
    schritt = rate // TAKT
    n = hz.shape[1] // schritt
    huelle = hz[:, :n * schritt].reshape(hz.shape[0], n, schritt).mean(axis=2)
    return np.log(huelle + 1e-3)


HOCH_JE_TAKT = 0.003                # wie schnell sich das Ohr an einen lauter werdenden Dauerton gewöhnt (~3 s)


def boden_folgen(log, boden=None):
    """Dauergeräusch je Schneckenort mitverfolgen (Lüfter, Brummen, Rauschen): fällt der Pegel, folgt der Boden sofort,
    steigt er, nur langsam. So hebt sich alles Neue, vor allem Sprache, ab. Im Ohr macht das die Rückmeldung vom
    Hirnstamm an die äußeren Haarzellen (olivocochleäres System), die Dauerrauschen dämpft.
    log (64, T) -> (Boden (64, T), letzter Boden (64,))"""
    b = log[:, :30].min(axis=1) if boden is None else boden.copy()
    aus = np.empty_like(log)
    for t in range(log.shape[1]):
        x = log[:, t]
        b = np.where(x < b, x, b + HOCH_JE_TAKT * (x - b))
        aus[:, t] = b
    return aus, b


def zusammensetzen(log, boden, vorher=None):
    """Hüllen über dem Dauergeräusch je Ort, dazu die Neueinsatz-Spur (steigender Pegel je Ort)."""
    log = log - boden
    erst = log[:, :1] if vorher is None else vorher[:, None]
    einsatz = np.maximum(np.diff(log, axis=1, prepend=erst), 0)
    return np.concatenate([log, einsatz * 4], axis=0).T.astype(np.float32)


def eingang(ton, rate=16000, schnecke=None):
    """Schwingung -> (Zeit, 128): gestauchte Hüllen je Ort + Neueinsatz je Ort (ganzer Satz auf einmal)."""
    log = huellen_log(ton, rate, schnecke)
    return zusammensetzen(log, boden_folgen(log)[0])


def _torch():
    import torch
    return torch


def netz_bauen(breite=192):
    torch = _torch()
    nn = torch.nn

    class Kausal(nn.Module):
        def __init__(self, ein, aus, k, d=1):
            super().__init__()
            self.pad = (k - 1) * d
            self.c = nn.Conv1d(ein, aus, k, dilation=d)

        def forward(self, x):                               # x (B, C, T), nur Vergangenheit
            return self.c(nn.functional.pad(x, (self.pad, 0)))

    class Hoerrinde(nn.Module):
        def __init__(self):
            super().__init__()
            self.a1 = nn.Sequential(Kausal(128, breite, 5), nn.GELU(), Kausal(breite, breite, 5, 2), nn.GELU())
            self.stg = nn.GRU(breite, breite, num_layers=2, batch_first=True)
            self.merkmal = nn.Linear(breite, len(MERKMALE))
            self.laut = nn.Linear(breite + len(MERKMALE), len(ZEICHEN))
            m = torch.tensor([merkmale(z) if z in LAUTE else [0.0] * len(MERKMALE) for z in ZEICHEN])
            self.register_buffer("laut_merkmale", m)          # welche Merkmale gehören zu welchem Laut

        def forward(self, x, zustand=None):                 # x (B, T, 128)
            h = self.a1(x.transpose(1, 2)).transpose(1, 2)
            h, zustand = self.stg(h, zustand)
            mk = self.merkmal(h)
            laut = self.laut(torch.cat([h, torch.sigmoid(mk)], dim=-1))
            return laut, mk, zustand

    return Hoerrinde()


class Hoerrinde:
    """Gelerntes Netz laden und Stück für Stück hören (Zustand bleibt erhalten, wie im Gehirn)."""

    def __init__(self, pfad, faeden=2):
        torch = _torch()
        torch.set_num_threads(faeden)
        self.netz = netz_bauen()
        self.netz.load_state_dict(torch.load(pfad, map_location="cpu"))
        self.netz.eval()
        self.zustand = None

    def hoeren(self, eing):
        """eing (T, 128) -> (Laut-Wahrscheinlichkeiten (T, Zeichen), Merkmale (T, 16))."""
        torch = _torch()
        with torch.no_grad():
            laut, mk, self.zustand = self.netz(torch.from_numpy(eing)[None], self.zustand)
        return torch.softmax(laut[0], -1).numpy(), torch.sigmoid(mk[0]).numpy()

    def neu(self):
        self.zustand = None
