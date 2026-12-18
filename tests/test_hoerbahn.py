"""Prüfungen des neu gebauten Hörwegs: jedes Teil tut, was sein Vorbild tut, und rechnet Stück für Stück gleich."""
import inspect

import numpy as np

from true_hearing.leitungen import (ANNAHME, LEITUNGEN, TAKTE_MS, TEILE, WERTARTEN, finde, ist_steckplatz,
                                     steckplatz_wert)
from true_hearing.ohr.innenohr import Innenohr, _pegel_amplitude
from true_hearing.ohr.mittelohr import Mittelohr
from true_hearing.ohr.hoernerv_fasern import HOECHSTRATE, Hoerfasern
from true_hearing.hirnstamm.schneckenkern_zellen import Schneckenkernzellen
from true_hearing.hirnstamm.olive_zellen import Olive, Schleifenbahn
from true_hearing.hirnstamm.huegel import BAENDER_HZ, Huegel
from true_hearing.thalamus_kerne import Thalamus
from true_hearing.rinde.hoerfelder import TONHOEHE_ZELLEN, Guertel, Hoerkern, Parabelt, _oktaven
from true_hearing.signal import RATE

KLASSEN = {"Mittelohr": Mittelohr, "Innenohr": Innenohr, "Hoerfasern": Hoerfasern,
           "Schneckenkernzellen": Schneckenkernzellen, "Olive": Olive, "Schleifenbahn": Schleifenbahn,
           "Huegel": Huegel, "Thalamus": Thalamus, "Hoerkern": Hoerkern, "Guertel": Guertel, "Parabelt": Parabelt}


def _stueckweise(teil, y, groessen):
    teil.neu()
    aus, i = [], 0
    for n in groessen:
        if i >= y.size:
            break
        aus.append(teil(y[i:i + n]))
        i += n
    return np.concatenate(aus, axis=-1)


# --- Leitungen (gemeinsames Format aller Gehirnteile) -------------------------------------------------------------
def test_leitungen_im_gemeinsamen_format():
    namen = [l.name for l in LEITUNGEN]
    assert len(namen) == len(set(namen)), "jede Leitung von>ziel nur einmal"
    for l in LEITUNGEN:
        assert l.von in TEILE and l.nach in TEILE, l.name
        assert l.takt in TAKTE_MS, l.name
        assert l.felder, l.name
        for f in l.felder:
            assert f.wertart in WERTARTEN, (l.name, f.name)
            assert f.kanaele >= 1
            if f.wertart == "physikalisch":
                assert f.bereich, f"{l.name}.{f.name}: eigene Einheit braucht einen Bereich"
        if l.verzug_im_teil:
            assert l.verzug_ms > 0 and l.verzug_im_teil in KLASSEN, l.name


def _parameter(klasse):
    params = dict(inspect.signature(klasse.__call__).parameters)
    for name, f in inspect.getmembers(klasse, inspect.isfunction):     # auch eigene Ausgänge wie moc_staerke()
        params[name] = f
        params.update(inspect.signature(f).parameters)
    return params


def test_gebaute_teile_nehmen_ihre_leitungen_an():
    for code, klasse in KLASSEN.items():
        assert any(t == ("gebaut", code) for t in TEILE.values()), code
        params = _parameter(klasse)
        for l in LEITUNGEN:
            if l.intern:
                continue
            for ende in (l.von, l.nach):
                if TEILE[ende][1] != code or (ende == l.von and l.steckplatz):   # leere Leitung: Absender gibt noch nichts
                    continue
                for f in l.felder:
                    p = ANNAHME[code].get(f"{l.name}.{f.name}")
                    assert p, f"{code} hat keine Annahme für {l.name}.{f.name}"
                    assert p == "Rückgabe" or p in params, f"{code} fehlt Parameter {p}"


def test_steckplaetze_liefern_ruhewert_und_empfaenger_laeuft_damit():
    leer = [l for l in LEITUNGEN if ist_steckplatz(l)]
    assert {"aufm>rtn", "hs_retik>rtn", "hs_trigsens>hs_dcn", "colli>hs_olivoc", "efferenz>links", "sl_guertel_l>links",
            "aufm>sl_guertel_l"} <= {l.name for l in leer}
    for l in leer:
        code = TEILE[l.nach][1]
        if code is None:
            continue
        params = _parameter(KLASSEN[code])
        for f in l.felder:
            w = steckplatz_wert(l, f.name, takte=3)
            assert w["leer"] and np.all(w["wert"] == (1.0 if f.wertart == "stellend" else 0.0))
            p = params[ANNAHME[code][f"{l.name}.{f.name}"]]
            assert p.default is None or p.default == f.ruhewert, f"{l.name}.{f.name}: Vorgabe {p.default}"
    # Thalamus und Hügel laufen mit ausdrücklich leeren Rückmeldungen genauso wie ohne
    rv = steckplatz_wert(finde("links>thal"), "rinde_verstaerkung")["wert"][:, 0]
    profil = np.random.default_rng(1).random((64, 50)).astype(np.float32)
    t = Thalamus()
    ohne = t(profil)["an_rinde"]
    t.neu()
    mit = t(profil, rinde_verstaerkung=rv, aufmerksamkeit=1.0, wach=1.0)["an_rinde"]
    assert np.allclose(ohne, mit)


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
        st = np.concatenate([t[s] for t in teile], -1)
        assert st.shape == ganz[s].shape, s
        assert np.abs(ganz[s] - st).max() < 1e-4 * max(np.abs(ganz[s]).max(), 1e-6), s


# --- Olive und Schleifenbahn -------------------------------------------------------------------------------------
def _busch(y):
    io = Innenohr()
    hf = Hoerfasern(io)
    return Schneckenkernzellen()(hf(io(np.asarray(y, np.float32), moc=0)))["busch"]


def _rauschen(n, spl=60, seed=0):
    x = np.random.default_rng(seed).standard_normal(n + 40)
    return np.convolve(x, np.ones(4) / 4, "same") * _pegel_amplitude(spl)


def test_olive_misst_den_zeitunterschied_beider_ohren():
    n = int(0.4 * RATE)
    x = _rauschen(n)
    for verz in (0, 5, -8):                                   # 0 ms, +0,31 ms, -0,5 ms
        links, rechts = x[20:20 + n], x[20 - verz:20 - verz + n]
        o = Olive(_IO.mitten)(_busch(links), _busch(rechts))
        assert abs(np.median(o["itd_s"][3200:]) - verz / RATE) < 0.7 / RATE * 1.01


def test_olive_vergleicht_die_lautstaerke_beider_ohren():
    n = int(0.4 * RATE)
    x = _rauschen(n)[:n]
    werte = []
    for unterschied in (0, 10, 20):
        o = Olive(_IO.mitten)(_busch(x), _busch(x * 10 ** (-unterschied / 20)))
        werte.append(float(np.median(o["ild"][3200:])))
    assert abs(werte[0]) < 0.05 and 0.3 < werte[1] < werte[2]
    o = Olive(_IO.mitten)(_busch(x * 0.3), _busch(x))
    assert np.median(o["ild"][3200:]) < -0.3                  # rechts lauter = negativ


def test_olive_mit_einem_mikrofon_ehrlich_leer_und_rueckmeldung_folgt_aufmerksamkeit():
    o = Olive(_IO.mitten)
    assert o(_busch(_rauschen(1600)[:1600]))["itd_s"] is None
    assert o.moc_staerke(0) == 0 and o.moc_staerke(2) == 2 and o.moc_staerke(5) == 2


def test_schleifenbahn_hemmt_echos_aber_nicht_neue_laute():
    for verz_ms, echo_bleibt in ((5, False), (40, True)):
        y = np.zeros(int(0.3 * RATE))
        y[1600:1608] = _pegel_amplitude(80)
        y[1600 + verz_ms * 16:1608 + verz_ms * 16] += _pegel_amplitude(77)
        _, z = _kern(y)
        e = Schleifenbahn()(z["oktopus"])["einsatz"].mean(0)
        erst, echo = e[100:104].max(), e[100 + verz_ms:104 + verz_ms].max()
        assert erst > 0.3
        assert (echo > 0.5 * erst) == echo_bleibt


def test_olive_und_schleifenbahn_stueckweise_gleich():
    n = RATE // 4
    x = _rauschen(n)
    bl, br = _busch(x[20:20 + n]), _busch(x[15:15 + n])
    ol = Olive(_IO.mitten)
    ganz = ol(bl, br)
    ol.neu()
    teile, i = [], 0
    for k in [1, 15, 17, 160, 333, 1600, 7, RATE]:
        if i >= n:
            break
        teile.append(ol(bl[:, i:i + k], br[:, i:i + k]))
        i += k
    for s, grenze in (("itd_karte", 1e-4 * np.abs(ganz["itd_karte"]).max()), ("ild", 2e-3)):   # ild: Rundung im Log
        st = np.concatenate([t[s] for t in teile], -1)
        assert np.abs(ganz[s] - st).max() < grenze, s
    okt = np.random.default_rng(1).random((64, 200)).astype(np.float32) * (np.random.default_rng(2).random((64, 200)) > 0.9)
    sb = Schleifenbahn()
    g = sb(okt)["einsatz"]
    sb.neu()
    st = np.concatenate([sb(okt[:, a:b])["einsatz"] for a, b in ((0, 1), (1, 50), (50, 51), (51, 200))], 1)
    assert np.abs(g - st).max() < 1e-6


# --- Unterer Hügel und Thalamus ----------------------------------------------------------------------------------
def _bis_huegel(y):
    io = Innenohr()
    z = Schneckenkernzellen()(Hoerfasern(io)(io(np.asarray(y, np.float32), moc=0)))
    s = Schleifenbahn()(z["oktopus"])
    h = Huegel()(z["stern"], z["busch"], s["einsatz"], s["hemmung"], lautheit=z["lautheit"], spindel=z["spindel"])
    return z, h


def test_huegel_ist_auf_schwankungstempi_abgestimmt():
    t = np.arange(int(0.6 * RATE)) / RATE
    rng = np.random.default_rng(0)
    for fm in (4, 32):
        y = rng.standard_normal(t.size) * (1 + np.sin(2 * np.pi * fm * t)) * _pegel_amplitude(60) / 2
        _, h = _bis_huegel(y)
        band = h["modulation"][:, :, 200:].mean((0, 2))
        i = BAENDER_HZ.index(fm)
        assert band[i] >= band.max() * 0.95 or band[i] > band[BAENDER_HZ.index(4 if fm == 32 else 32)] * 1.5


def test_huegel_findet_den_grundton_auch_wenn_er_fehlt():
    t = np.arange(int(0.5 * RATE)) / RATE
    for f0, ab in ((150, 1), (150, 3), (220, 1)):
        y = sum(np.sin(2 * np.pi * k * f0 * t) for k in range(ab, 12))
        _, h = _bis_huegel(y / np.std(y) * _pegel_amplitude(60) / np.sqrt(2))
        assert abs(np.nanmedian(h["f0_hz"][5:]) / f0 - 1) < 0.03
        assert np.median(h["klarheit"][5:]) > 0.8
    _, h = _bis_huegel(np.random.default_rng(0).standard_normal(t.size) * _pegel_amplitude(60))
    assert np.isnan(h["f0_hz"][5:]).mean() > 0.8                  # Rauschen hat keinen Grundton


def _ton(f, s=0.1, spl=65):
    t = np.arange(int(s * RATE)) / RATE
    return _pegel_amplitude(spl) * np.sin(2 * np.pi * f * t) * np.minimum(1, np.minimum(t, s - t) / 0.005)


def test_thalamus_gewoehnt_sich_an_wiederholtes_und_laesst_abweichendes_durch():
    folge = [1000] * 12 + [2000] + [1000]
    pause = np.zeros(int(0.2 * RATE))
    y = np.concatenate(sum([[_ton(f), pause] for f in folge], []))
    _, h = _bis_huegel(y)
    o = Thalamus()(h["profil"], h["einsatz"], lautheit=h["lautheit"])
    antwort = [o["an_rinde"][:, i * 300:i * 300 + 100].sum() for i in range(len(folge))]
    assert antwort[11] < 0.6 * antwort[0]                         # nach 12 gleichen Tönen deutlich schwächer
    assert antwort[12] > 1.15 * antwort[11]   # der abweichende Ton fällt auf (im Hauptkern schwach, stark erst in der Rinde)
    assert antwort[13] < antwort[12]


def test_thalamus_tor_und_schnellweg_an_den_mandelkern():
    knall = np.zeros(int(0.3 * RATE))
    knall[1600:1700] = np.random.default_rng(0).standard_normal(100) * _pegel_amplitude(90)
    _, h = _bis_huegel(knall)
    zu = Thalamus()(h["profil"], h["einsatz"], aufmerksamkeit=0, wach=0, lautheit=h["lautheit"])
    assert zu["an_rinde"].max() == 0                               # Tor zu: nichts zur Hörrinde ...
    assert zu["schnellweg"].max() > 0.3                            # ... aber der Knall erreicht den Mandelkern
    assert 100 <= int(np.argmax(zu["schnellweg"])) <= 110          # innerhalb ~10 ms
    folge = np.concatenate([_ton(1000), np.zeros(1600), _ton(1500)])
    _, h = _bis_huegel(folge)
    assert Thalamus()(h["profil"], h["einsatz"], lautheit=h["lautheit"])["schnellweg"].max() < 0.05   # Töne: kein Schreck


def test_huegel_und_thalamus_stueckweise_gleich():
    t = np.arange(int(0.3 * RATE)) / RATE
    y = sum(np.sin(2 * np.pi * k * 180 * t) for k in range(1, 8)) * _pegel_amplitude(60) / 3
    io = Innenohr()
    z = Schneckenkernzellen()(Hoerfasern(io)(io(y.astype(np.float32), moc=0)))
    s = Schleifenbahn()(z["oktopus"])
    hu = Huegel()
    ganz = hu(z["stern"], z["busch"], s["einsatz"], s["hemmung"], lautheit=z["lautheit"])
    th = Thalamus()
    tganz = th(ganz["profil"], ganz["einsatz"], lautheit=ganz["lautheit"])
    hu.neu()
    th.neu()
    teile, tteile, i = [], [], 0
    for k in [1, 15, 17, 160, 333, 1600, 7, RATE]:            # Proben; die ms-Leitungen werden passend geschnitten
        if i >= y.size:
            break
        a, b = i // 16, min(i + k, y.size) // 16
        teil = hu(z["stern"][:, a:b], z["busch"][:, i:i + k], s["einsatz"][:, a:b], s["hemmung"][:, a:b],
                  lautheit=z["lautheit"][a:b])
        teile.append(teil)
        tteile.append(th(teil["profil"], teil["einsatz"], lautheit=teil["lautheit"]))
        i += k
    for name in ("profil", "modulation"):
        st = np.concatenate([x[name] for x in teile], -1)
        assert np.abs(st - ganz[name]).max() < 1e-4 * np.abs(ganz[name]).max() + 1e-6, name
    for name in ("f0_hz", "klarheit"):
        st = np.concatenate([x[name] for x in teile])
        assert st.shape == ganz[name].shape and np.allclose(st, ganz[name], equal_nan=True, atol=1e-4), name
    for name in ("an_rinde", "schnellweg"):
        st = np.concatenate([x[name] for x in tteile], -1)
        assert np.abs(st - tganz[name]).max() < 1e-4 * max(np.abs(tganz[name]).max(), 1e-3), name


# --- Hörrinde (Stufe 6): Kern, Gürtel, Parabelt, links und rechts --------------------------------------------------
def _bis_thalamus(y):
    io = Innenohr()
    z = Schneckenkernzellen()(Hoerfasern(io)(io(np.asarray(y, np.float32), moc=0)))
    s = Schleifenbahn()(z["oktopus"])
    h = Huegel()(z["stern"], z["busch"], s["einsatz"], s["hemmung"], lautheit=z["lautheit"], spindel=z["spindel"])
    return Thalamus()(h["profil"], h["einsatz"], lautheit=h["lautheit"], tonhoehe=(h["f0_hz"], h["klarheit"]))


def _profil(f, ms=2000):
    """Klangprofil (orte, ms) direkt aus einer Formel über Oktave o und Zeit t (für Prüfungen nur der Rinde)."""
    o, t = _oktaven()[:, None], (np.arange(ms) / 1000)[None, :]
    return np.clip(f(o, t), 0, 1).astype(np.float32)


def test_hoerkern_links_fein_in_der_zeit_rechts_fein_in_der_tonhoehe():
    schwankung = _profil(lambda o, t: 0.4 + 0.4 * np.cos(2 * np.pi * 16 * t) + 0 * o)     # 16 Hz, flaches Spektrum
    rippel = _profil(lambda o, t: 0.4 + 0.4 * np.cos(2 * np.pi * 2 * o) + 0 * t)          # 2 Zyklen je Oktave, still
    st = {(s, n): Hoerkern(s)(x)["spektrotemporal"][:, :, 100:].mean()
          for s in ("links", "rechts") for n, x in (("zeit", schwankung), ("ton", rippel))}
    assert st[("links", "zeit")] > 2 * st[("rechts", "zeit")]
    assert st[("rechts", "ton")] > 2 * st[("links", "ton")]


def test_hoerkern_erkennt_die_wanderrichtung():
    k = Hoerkern("links")
    namen = k.filter_namen
    auf = [i for i, n in enumerate(namen) if n[1] > 0 and n[2] == "auf"]
    ab = [i for i, n in enumerate(namen) if n[1] > 0 and n[2] == "ab"]
    for richtung, vz in (("auf", -1), ("ab", 1)):
        k.neu()
        st = k(_profil(lambda o, t: 0.4 + 0.4 * np.cos(2 * np.pi * (0.5 * o + vz * 4 * t))))["spektrotemporal"][:, :, 100:]
        a, b = st[:, auf].mean(), st[:, ab].mean()
        assert (a > 1.1 * b) if richtung == "auf" else (b > 1.1 * a), richtung


def test_hoerkern_tonhoehenfeld_und_eigene_stimme():
    t = np.arange(int(0.5 * RATE)) / RATE
    y = sum(np.sin(2 * np.pi * k * 200 * t) for k in range(3, 12))             # Grundton 200 Hz fehlt
    th = _bis_thalamus(y / np.std(y) * _pegel_amplitude(60) / np.sqrt(2))
    r = Hoerkern("rechts")
    k = r(th["an_rinde"], th["tonhoehe_lage"], th["tonhoehe_klarheit"])
    beste = r.tonhoehe_mitten_hz[np.argmax(k["tonhoehe_karte"][:, 10:].mean(1))]
    assert abs(np.log2(beste / 200)) < 1 / 12 * 2                               # höchstens 2 Halbtöne daneben
    assert k["tonhoehe_karte"].shape[0] == TONHOEHE_ZELLEN
    r.neu()
    still = r(th["an_rinde"], efferenz=1.0)                                     # eigene Stimme erwartet
    assert still["aktivitaet"].mean() < 0.5 * k["aktivitaet"].mean()


def test_hoerkern_gewoehnt_sich_abweichendes_faellt_auf():
    pause = np.zeros(int(0.2 * RATE))
    def antwort(folge):
        th = _bis_thalamus(np.concatenate(sum([[_ton(f, spl=50), pause] for f in folge], [])))
        i = len(folge) - 1
        return Hoerkern("links")(th["an_rinde"])["aktivitaet"][:, i * 30:i * 30 + 15].sum()
    # derselbe 4-kHz-Ton: als Abweichler nach 12 x 1 kHz stärker als nach 12 x sich selbst (Ulanovsky 2003)
    assert antwort([1000] * 12 + [4000]) > 1.3 * antwort([4000] * 13)


def test_hoerkern_rueckmeldung_hebt_den_gehoerten_ort_und_senkt_die_nachbarn():
    k = Hoerkern("links")
    o = _oktaven()
    an = k(_profil(lambda oo, t: 0.6 * np.exp(-(oo - o[32]) ** 2 / (2 * 0.1 ** 2)) + 0 * t, ms=600))["an_thal"][:, -1]
    assert an[32] > 1.2 and an[[26, 38]].min() < 0.95 and abs(an[0] - 1) < 0.05 and abs(an[63] - 1) < 0.05
    assert an.min() >= 0.5 and an.max() <= 1.5


def test_hoerguertel_mag_rauschbaender_und_gleiten():
    t = np.arange(int(0.6 * RATE)) / RATE
    rng = np.random.default_rng(0)
    X = np.fft.rfft(rng.standard_normal(t.size))
    f = np.fft.rfftfreq(t.size, 1 / RATE)
    X[(f < 707) | (f > 1414)] = 0
    band = np.fft.irfft(X, t.size)
    reize = {"ton": np.sin(2 * np.pi * 1000 * t) * _pegel_amplitude(40),
             "band": band / np.std(band) * _pegel_amplitude(40) / np.sqrt(2)}
    kern, guertel = {}, {}
    for n, y in reize.items():
        th = _bis_thalamus(y)
        k = Hoerkern("links")(th["an_rinde"])
        g = Guertel("links")(k["aktivitaet"], th["an_guertel"])
        kern[n], guertel[n] = k["aktivitaet"][:, 20:].mean(1).max(), g["muster"][:, 2, 20:].mean(1).max()
    # Kern antwortet auf beides ähnlich, der breite Gürtel-Baustein viel stärker auf das Rauschband (Rauschecker 1995)
    assert guertel["band"] / guertel["ton"] > 2 * kern["band"] / kern["ton"]
    gl = {}
    for n, (f1, f2) in (("auf", (500, 2000)), ("ab", (2000, 500))):
        ph = 2 * np.pi * np.cumsum(f1 * (f2 / f1) ** (t / t[-1])) / RATE
        th = _bis_thalamus(np.sin(ph) * _pegel_amplitude(60))
        g = Guertel("links")
        m = g(Hoerkern("links")(th["an_rinde"])["aktivitaet"], th["an_guertel"])["muster"][:, :, 10:50].mean((0, 2))
        gl[n] = (m[3] + m[5], m[4] + m[6])                     # (auf, ab) über beide Gleittempi
    assert gl["auf"][0] > 1.2 * gl["auf"][1] and gl["ab"][1] > 1.2 * gl["ab"][0]


def test_hoerguertel_rechts_hoert_die_melodie():
    t = np.arange(int(0.6 * RATE)) / RATE
    mel = {}
    for n, (f1, f2) in (("auf", (150, 250)), ("ab", (250, 150))):
        ph = 2 * np.pi * np.cumsum(f1 * (f2 / f1) ** (t / t[-1])) / RATE
        y = sum(np.sin(k * ph) for k in range(1, 10))
        th = _bis_thalamus(y / np.std(y) * _pegel_amplitude(60) / np.sqrt(2))
        k = Hoerkern("rechts")(th["an_rinde"], th["tonhoehe_lage"], th["tonhoehe_klarheit"])
        mel[n] = Guertel("rechts")(k["aktivitaet"], th["an_guertel"], k["tonhoehe_karte"])["melodie"][:, 10:].mean(1)
    assert mel["auf"][0] > 3 * mel["auf"][1] and mel["ab"][1] > 3 * mel["ab"][0]


def test_parabelt_haengt_von_der_reihenfolge_ab_guertel_nicht():
    a = np.zeros((64, 8, 10), np.float32)
    b = np.zeros((64, 8, 10), np.float32)
    a[10:20, 0] = 1                                            # Muster A
    b[40:50, 1] = 1                                            # Muster B
    still = np.zeros((64, 8, 5), np.float32)
    ab = Parabelt("links")(np.concatenate([a, b, still], -1))["folge"][:, :, -1]
    ba = Parabelt("links")(np.concatenate([b, a, still], -1))["folge"][:, :, -1]
    assert np.abs(ab - ba).max() > 0.05                        # 150 ms später noch: AB ist nicht BA
    a_merkmal = 3 * 8 + 0                                      # Ortsgruppe 3 (Orte 12-15), Merkmal 0 = Muster A
    assert ab[a_merkmal, -1] > 2 * ab[a_merkmal, 0]            # A liegt 250 ms zurück: nur das lange Fenster hat es noch


def test_hoerrinde_stueckweise_gleich():
    rng = np.random.default_rng(3)
    an = rng.random((64, 1500)).astype(np.float32) * 0.5
    breit = rng.random((64, 1500)).astype(np.float32) * 0.3
    lage = rng.random(150).astype(np.float32)
    teile = [1, 15, 17, 160, 333, 7, 400, 1000]
    for seite in ("links", "rechts"):
        k, g, p = Hoerkern(seite), Guertel(seite), Parabelt(seite)
        def lauf(groessen):
            for x in (k, g, p):
                x.neu()
            aus, i, j = [], 0, 0
            for n in groessen:
                if i >= an.shape[1]:
                    break
                n10 = (i + n) // 10 - i // 10
                ke = k(an[:, i:i + n], lage[j:j + n10], None)
                ge = g(ke["aktivitaet"], breit[:, i:i + n], ke.get("tonhoehe_karte"))
                pe = p(ge["muster"], ge.get("melodie"))
                aus.append((ke["spektrotemporal"], ke["huelle"], ke["an_thal"], ge["muster"], pe["folge"]))
                i, j = i + n, j + n10
            return [np.concatenate(x, -1) for x in zip(*aus)]
        ganz, stueck = lauf([1500]), lauf(teile)
        for x, y in zip(ganz, stueck):
            assert x.shape == y.shape and np.abs(x - y).max() < 1e-4, seite


def test_verbindungskopf_jeder_datei_passt_zur_leitungsliste():
    import os
    from true_hearing import verbindungen_kopf as vk
    for datei, ids in vk.bausteine_je_datei().items():
        text = open(os.path.join(vk.HIER, datei), encoding="utf-8").read()
        assert text.startswith(vk.ANF), f"{datei}: Kopf fehlt oder steht nicht ganz oben"
        kopf = vk.kopf_lesen(text)
        im_kopf = {}
        for a, b, zustand in kopf:
            if zustand.startswith(("verbunden", "Steckplatz")):
                im_kopf[f"{a}>{b}"] = zustand
        erwartet = {l.name: l for l in LEITUNGEN if l.von in ids or l.nach in ids}
        assert set(im_kopf) == set(erwartet), (datei, set(im_kopf) ^ set(erwartet))
        for name, zustand in im_kopf.items():
            assert zustand.startswith("Steckplatz") == ist_steckplatz(erwartet[name]), (datei, name)
            assert f"Takt {erwartet[name].takt}" in zustand, (datei, name)
