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


LAUT_TAKT = TAKT // 2             # Laut-Ausgaben je Sekunde (20 ms): Laute dauern 50-150 ms, das reicht


def netz_bauen(breite=192):
    """Kleines lernendes Netz nach Vorbild der Hörrinde: Eingang je Zeitpunkt angleichen, zwei kurze Faltungen
    (Klangmuster über Tonhöhe und Zeit, die zweite halbiert den Takt auf 50 je Sekunde), dann ein Gedächtnis über
    etwa 300 ms (GRU), daraus 16 Lautmerkmale und die Laute samt Wortgrenze. Rechnet nur mit Vergangenheit."""
    torch = _torch()
    nn = torch.nn
    F = nn.functional

    class Hoerrinde(nn.Module):
        def __init__(self):
            super().__init__()
            self.norm = nn.LayerNorm(128)                   # Eingang je Zeitpunkt angleichen (Pegel, Streuung)
            self.c1 = nn.Conv1d(128, breite, 5)
            self.c2 = nn.Conv1d(breite, breite, 5, stride=2)
            self.stg = nn.GRU(breite, breite, num_layers=2, batch_first=True)
            self.merkmal = nn.Linear(breite, len(MERKMALE))
            self.laut = nn.Linear(breite + len(MERKMALE), len(ZEICHEN))
            m = torch.tensor([merkmale(z) if z in LAUTE else [0.0] * len(MERKMALE) for z in ZEICHEN])
            self.register_buffer("laut_merkmale", m)          # welche Merkmale gehören zu welchem Laut

        def _kopf(self, h, zustand):
            h, zustand = self.stg(h, zustand)
            mk = self.merkmal(h)
            return self.laut(torch.cat([h, torch.sigmoid(mk)], dim=-1)), mk, zustand

        def forward(self, x, zustand=None):                 # x (B, T, 128) -> (B, ceil(T/2), ...)
            h = F.pad(self.norm(x).transpose(1, 2), (4, 0))
            h = F.pad(F.gelu(self.c1(h)), (4, 0))
            h = F.gelu(self.c2(h)).transpose(1, 2)
            return self._kopf(h, zustand)

        def strom(self, x, z=None):
            """Stück für Stück hören, genau gleich wie forward über den ganzen Satz. z = Zustand vom letzten Stück."""
            B, t = x.shape[0], x.shape[1]
            if z is None:
                z = (x.new_zeros(B, 128, 4), x.new_zeros(B, self.c1.out_channels, 4), 0, None)
            xh, hh, n, g = z
            xx = torch.cat([xh, self.norm(x).transpose(1, 2)], 2)
            h1 = torch.cat([hh, F.gelu(self.c1(xx))], 2)  # Indizes n-4 .. n+t-1
            s = 2 * ((n + 1) // 2) - n                      # erste Ausgabe beginnt bei gerader Stelle
            if h1.shape[2] - s >= 5:
                h = F.gelu(self.c2(h1[:, :, s:])).transpose(1, 2)
                laut, mk, g = self._kopf(h, g)
            else:
                laut = x.new_zeros(B, 0, len(ZEICHEN))
                mk = x.new_zeros(B, 0, len(MERKMALE))
            return laut, mk, (xx[:, :, -4:], h1[:, :, -4:], n + t, g)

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
        """eing (T, 128) -> (Laut-Wahrscheinlichkeiten (T/2, Zeichen), Merkmale (T/2, 16)), 50 je Sekunde."""
        torch = _torch()
        with torch.no_grad():
            laut, mk, self.zustand = self.netz.strom(torch.from_numpy(eing)[None], self.zustand)
        return torch.softmax(laut[0], -1).numpy(), torch.sigmoid(mk[0]).numpy()

    def neu(self):
        self.zustand = None
