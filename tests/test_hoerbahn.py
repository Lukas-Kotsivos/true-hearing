"""Prüfungen des neu gebauten Hörwegs: jedes Teil tut, was sein Vorbild tut, und rechnet Stück für Stück gleich."""
import inspect

import numpy as np

from true_hearing.leitungen import ANNAHME, LEITUNGEN, TEILE
from true_hearing.ohr.innenohr import Innenohr, _pegel_amplitude
from true_hearing.ohr.mittelohr import Mittelohr
from true_hearing.ohr.hoernerv_fasern import HOECHSTRATE, Hoerfasern
from true_hearing.hirnstamm.schneckenkern_zellen import Schneckenkernzellen
from true_hearing.signal import RATE

KLASSEN = {"mittelohr": Mittelohr, "innenohr": Innenohr, "hoernerv": Hoerfasern, "schneckenkern": Schneckenkernzellen}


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


# --- Hörnerv -----------------------------------------------------------------------------------------------------
_IO = Innenohr()
_HF = Hoerfasern(_IO)
_K = 40


def _fasern(spl, f=None, s=0.4, vorlauf=1600):
    f = f or _IO.mitten[_K]
    _IO.neu()
    _HF.neu()
    y = np.concatenate([np.zeros(vorlauf, np.float32), _sinus(f, _pegel_amplitude(spl), s)])
    return _HF(_IO(y, moc=0))


def test_fasersorten_haben_gestaffelte_schwellen_und_bereiche():
    leise = {s: r[_K, -3200:].mean() for s, r in _fasern(10).items()}
    mittel = {s: r[_K, -3200:].mean() for s, r in _fasern(40).items()}
    laut = {s: r[_K, -3200:].mean() for s, r in _fasern(70).items()}
    assert leise["hoch"] > 60 + 50                  # empfindliche Fasern feuern schon bei 10 dB deutlich mehr
    assert leise["niedrig"] < 5                     # unempfindliche noch nicht
    assert mittel["hoch"] > 0.95 * HOECHSTRATE      # bei 40 dB sind die empfindlichen voll
    assert laut["niedrig"] < 0.8 * HOECHSTRATE      # die unempfindlichen unterscheiden auch bei 70 dB noch
    assert laut["niedrig"] > mittel["niedrig"] + 50


def test_hoernerv_gewoehnt_sich_nach_dem_einsatz():
    r = _fasern(60)["hoch"][_K]
    je3ms = r[1600:1600 + 48 * 40].reshape(40, 48).mean(1)
    dauer = r[-3200:].mean()
    assert 2.0 < je3ms[:2].max() / dauer < 5.0      # Einsatz 2- bis 5-mal so stark
    assert abs(je3ms[-5:].mean() / dauer - 1) < 0.15   # nach ~100 ms auf Dauerniveau


def test_hoernerv_feuert_bis_1khz_im_takt():
    def bindung(f):
        k = int(np.argmin(abs(_IO.mitten - f)))
        r = _fasern(50, _IO.mitten[k], vorlauf=0)["hoch"][k, 3200:]
        phase = np.exp(2j * np.pi * _IO.mitten[k] * np.arange(3200, 3200 + r.size) / RATE)
        return abs((r * phase).sum()) / r.sum()
    assert bindung(300) > 0.4
    assert bindung(4000) < 0.1


def test_hoernerv_stueckweise_gleich():
    y = (np.random.default_rng(2).standard_normal(RATE // 2) * _pegel_amplitude(65)).astype(np.float32)
    io = Innenohr()
    hz = io(y)
    hf = Hoerfasern(io)
    ganz = hf(hz)
    hf.neu()
    teile, i = [], 0
    for n in [1, 15, 17, 160, 333, 1600, 7, RATE]:
        if i >= hz.shape[1]:
            break
        teile.append(hf(hz[:, i:i + n]))
        i += n
    for s in ganz:
        st = np.concatenate([t[s] for t in teile], 1)
        assert np.abs(ganz[s] - st).max() < 1e-4 * np.abs(ganz[s]).max()


# --- Schneckenkern -----------------------------------------------------------------------------------------------
_SK = Schneckenkernzellen()


def _kern(y, moc=0.0):
    _IO.neu()
    _HF.neu()
    _SK.neu()
    f = _HF(_IO(np.asarray(y, np.float32), moc=moc))
    return f, _SK(f)


def _vokal(spl, s=0.4):
    t = np.arange(int(s * RATE)) / RATE
    y = np.zeros_like(t)
    for h in range(1, 60):                              # Grundton 120 Hz, Formanten bei 700 und 1200 Hz
        f = h * 120
        y += (np.exp(-((f - 700) / 120) ** 2) + 0.7 * np.exp(-((f - 1200) / 150) ** 2) + 0.02) * np.sin(2 * np.pi * f * t)
    return y / np.sqrt(np.mean(y ** 2)) * _pegel_amplitude(spl) / np.sqrt(2)


def test_buschzellen_feuern_genauer_im_takt_als_der_nerv():
    k = int(np.argmin(abs(_IO.mitten - 300)))
    f, z = _kern(_sinus(_IO.mitten[k], _pegel_amplitude(50)))
    phase = np.exp(2j * np.pi * _IO.mitten[k] * np.arange(3200, 6400) / RATE)
    bindung = lambda r: abs((r * phase).sum()) / r.sum()
    nerv = bindung(0.5 * (f["hoch"][k, 3200:6400] + f["mittel"][k, 3200:6400]))
    assert bindung(z["busch"][k, 3200:6400]) > nerv + 0.1


def test_sternzellen_halten_das_klangprofil_von_leise_bis_laut_und_im_laerm():
    ziel = 10 * np.log10((_IO.basilarmembran(_vokal(60).astype(np.float32))[:, 3200:] ** 2).mean(1))
    ks = slice(3, 45)
    guete = lambda p: np.corrcoef(p[ks], ziel[ks])[0, 1]
    for spl in (30, 70, 90):
        f, z = _kern(_vokal(spl), moc=1.0)
        assert guete(z["stern"][:, 200:].mean(1)) > 0.85, spl
    f, z = _kern(_vokal(90), moc=0.0)
    assert guete(f["hoch"][:, 3200:].mean(1)) < 0.75          # die empfindlichen Fasern allein sind gesättigt
    assert guete(z["stern"][:, 200:].mean(1)) > 0.85
    rng = np.random.default_rng(0)
    laerm = _vokal(70) + rng.standard_normal(_vokal(70).size) * _pegel_amplitude(70) / np.sqrt(2)   # gleich laut
    f, z = _kern(laerm, moc=1.0)
    assert guete(z["stern"][:, 200:].mean(1)) > guete(f["hoch"][:, 3200:].mean(1)) + 0.1


def test_oktopuszellen_melden_den_einsatz_und_schweigen_im_dauerton():
    rng = np.random.default_rng(0)
    y = np.concatenate([np.zeros(3200), rng.standard_normal(3200) * _pegel_amplitude(60)])
    _, z = _kern(y)
    o = z["oktopus"].mean(0)
    assert int(np.argmax(o)) in range(200, 210)                # innerhalb ~10 ms nach dem Einsatz (bei 200 ms)
    assert o[300:].mean() < o.max() / 4


def test_spindelzellen_reagieren_auf_eine_kerbe_im_spektrum():
    rng = np.random.default_rng(3)
    n = int(0.4 * RATE)
    X = np.fft.rfft(rng.standard_normal(n))
    fr = np.fft.rfftfreq(n, 1 / RATE)
    fk = _IO.mitten[_K]
    antwort = {}
    for kerbe in (False, True):
        Y = X.copy()
        if kerbe:
            Y[(fr > fk / 1.15) & (fr < fk * 1.15)] = 0
        y = np.fft.irfft(Y, n)
        _, z = _kern(y / np.std(y) * _pegel_amplitude(60) / np.sqrt(2))
        antwort[kerbe] = z["spindel"][_K, 100:].mean()
    assert antwort[True] > 3 * antwort[False]


def test_schneckenkern_stueckweise_gleich():
    y = (np.random.default_rng(4).standard_normal(RATE // 2) * _pegel_amplitude(65)).astype(np.float32)
    _IO.neu()
    _HF.neu()
    f = _HF(_IO(y))
    sk = Schneckenkernzellen()
    ganz = sk(f)
    sk.neu()
    teile, i = [], 0
    for n in [1, 15, 17, 160, 333, 1600, 7, RATE]:
        if i >= y.size:
            break
        teile.append(sk({s: r[:, i:i + n] for s, r in f.items()}))
        i += n
    for s in ganz:
        st = np.concatenate([t[s] for t in teile], 1)
        assert st.shape == ganz[s].shape, s
        assert np.abs(ganz[s] - st).max() < 1e-4 * max(np.abs(ganz[s]).max(), 1e-6), s
