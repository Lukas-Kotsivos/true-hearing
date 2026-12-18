"""Prüfungen des neu gebauten Hörwegs: jedes Teil tut, was sein Vorbild tut, und rechnet Stück für Stück gleich."""
import inspect

import numpy as np

from true_hearing.leitungen import ANNAHME, LEITUNGEN, TEILE
from true_hearing.ohr.innenohr import Innenohr, _pegel_amplitude
from true_hearing.ohr.mittelohr import Mittelohr
from true_hearing.signal import RATE

KLASSEN = {"mittelohr": Mittelohr, "innenohr": Innenohr}


def _stueckweise(teil, y, groessen):
    teil.neu()
    aus, i = [], 0
    for n in groessen:
        if i >= y.size:
            break
        aus.append(teil(y[i:i + n]))
        i += n
    return np.concatenate(aus, axis=-1)


# --- Leitungen ---------------------------------------------------------------------------------------------------
def test_leitungen_verbinden_nur_bekannte_teile():
    for l in LEITUNGEN:
        assert l.von in TEILE and l.nach in TEILE, l.name
        if TEILE[l.nach] == "steckplatz" or TEILE[l.von] == "steckplatz":
            assert l.bis_dahin or not l.rueck, f"{l.name}: Rückmeldung von einem Steckplatz braucht 'bis_dahin'"


def test_gebaute_teile_nehmen_ihre_leitungen_an():
    for teil, klasse in KLASSEN.items():
        assert TEILE[teil] == "gebaut"
        params = inspect.signature(klasse.__call__).parameters
        for l in LEITUNGEN:
            if l.nach == teil or l.von == teil:
                p = ANNAHME[teil].get(l.name)
                assert p, f"{teil} hat keine Annahme für {l.name}"
                assert p == "Rückgabe" or p in params, f"{teil}.__call__ fehlt Parameter {p}"


# --- Mittelohr ---------------------------------------------------------------------------------------------------
def _sinus(f, amp, s=1.0):
    t = np.arange(int(s * RATE)) / RATE
    return (amp * np.sin(2 * np.pi * f * t)).astype(np.float32)


def test_mittelohr_hebt_3khz_an_und_daempft_tiefe():
    m = Mittelohr()
    gew = {}
    for f in (100, 1000, 3000):
        m.neu()
        gew[f] = 20 * np.log10(np.abs(m(_sinus(f, 0.01))[4000:]).max() / 0.01)
    assert 8 < gew[3000] < 12            # Gehörgang-Resonanz ~10 dB
    assert abs(gew[1000]) < 2
    assert gew[100] < -6                 # Mittelohr überträgt ganz Tiefes schwach


def test_steigbuegelreflex_daempft_laut_mit_verzoegerung():
    m = Mittelohr()
    x = np.concatenate([np.zeros(RATE // 2, np.float32), _sinus(1000, 0.9)])
    huelle = 20 * np.log10(np.abs(m(x)).reshape(-1, 160).max(1) + 1e-9)
    einsatz = 50
    assert huelle[einsatz + 4] > huelle[einsatz + 1] - 1.5      # die ersten ~50 ms ungedämpft
    assert huelle[-1] < huelle[einsatz + 1] - 5                 # danach deutlich gedämpft
    m.neu()
    assert np.abs(m(x, reflex_oben=0.0)).max() > 0.85           # Reflex von oben abschaltbar


def test_mittelohr_stueckweise_gleich():
    y = np.random.default_rng(0).standard_normal(RATE).astype(np.float32) * 0.5
    m = Mittelohr()
    ganz = m(y)
    stuecke = _stueckweise(m, y, [1, 15, 17, 999, 3333, 16, 7, RATE])
    assert np.abs(ganz - stuecke).max() < 1e-5 * np.abs(ganz).max()


# --- Innenohr ----------------------------------------------------------------------------------------------------
def test_aeussere_haarzellen_verstaerken_leise_und_stauchen_mittel():
    o = Innenohr()
    k = 40
    aus = []
    for spl in (10, 20, 40, 60, 100):
        bm = o.basilarmembran(_sinus(o.mitten[k], _pegel_amplitude(spl), 0.3))
        aus.append(20 * np.log10(np.abs(o.aeussere_haarzellen(bm)[k, 2000:]).max()))
    leise = (aus[1] - aus[0]) / 10
    mittel = (aus[3] - aus[2]) / 20
    assert 0.9 < leise < 1.1                  # unter dem Knick: linear
    assert 0.2 < mittel < 0.45                # 40-60 dB: gestaucht (Mensch ~0,2-0,3 dB je dB)
    assert aus[0] - (10 - 100) > 30           # leise Töne werden um > 30 dB verstärkt (hohe Orte)


def test_laerm_rueckmeldung_macht_schwankungen_im_rauschen_deutlicher():
    o = Innenohr()
    k = 40
    rng = np.random.default_rng(0)
    t = np.arange(2 * RATE) / RATE
    ton = _pegel_amplitude(65) * np.sin(2 * np.pi * o.mitten[k] * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 4 * t))
    y = (ton + rng.standard_normal(t.size) * _pegel_amplitude(62) / np.sqrt(2)).astype(np.float32)
    tiefe = {}
    for moc in (0.0, 1.0):
        o.neu()
        h = Innenohr.huellen(o(y, moc=moc))[k, 500:]
        a, b = np.percentile(h, 95), np.percentile(h, 5)
        tiefe[moc] = (a - b) / (a + b)
    assert tiefe[1.0] > tiefe[0.0] * 1.1


def test_innenohr_stueckweise_gleich():
    y = (np.random.default_rng(1).standard_normal(RATE) * _pegel_amplitude(70)).astype(np.float32)
    o = Innenohr()
    ganz = o(y)
    stuecke = _stueckweise(o, y, [1, 15, 17, 160, 333, 1600, 7, 5000, RATE])
    assert np.abs(ganz - stuecke).max() < 1e-5 * np.abs(ganz).max()
