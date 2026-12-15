"""Prüfungen mit künstlichen Tönen, bei denen die richtige Antwort bekannt ist. Aufruf: python -m unittest -v"""
import unittest
import numpy as np

from true_hearing import Hoerweg
from true_hearing.ohr import Schnecke, Aussenohr
from true_hearing.hirnstamm import Colliculus, Olive, Schneckenkern
from true_hearing.rinde import ThetaSchwinger
from true_hearing.signal import RATE, halbtoene

R = np.random.default_rng(0)


def ton(f0, dauer=0.3, obertoene=6, laut=0.2):
    t = np.arange(int(RATE * dauer)) / RATE
    y = sum(np.sin(2 * np.pi * f0 * h * t + R.uniform(0, 6)) / h for h in range(1, obertoene + 1))
    huelle = np.minimum(1, np.minimum(t / 0.02, (dauer - t) / 0.03))
    return (y * huelle * laut).astype(np.float32)


def gleit(f_start, f_ende, dauer=1.2):
    t = np.arange(int(RATE * dauer)) / RATE
    f = f_start * (f_ende / f_start) ** (t / dauer)
    ph = 2 * np.pi * np.cumsum(f) / RATE
    y = sum(np.sin(h * ph) / h for h in range(1, 6))
    return (0.2 * y * np.minimum(1, np.minimum(t / 0.03, (dauer - t) / 0.03))).astype(np.float32)


class TestOhr(unittest.TestCase):
    def test_schnecke_ort_passt_zur_tonhoehe(self):
        s = Schnecke()
        for f in (200, 1000, 4000):
            t = np.arange(RATE // 4) / RATE
            h = Schnecke.huellen(s(np.sin(2 * np.pi * f * t).astype(np.float32) * 0.2)).mean(1)
            self.assertLess(abs(np.log2(s.mitten[int(np.argmax(h))] / f)), 0.25)

    def test_aussenohr_hebt_3khz(self):
        a = Aussenohr()
        self.assertGreater(a.frequenzgang(np.array([3000.0]))[0], a.frequenzgang(np.array([500.0]))[0] + 5)


class TestHirnstamm(unittest.TestCase):
    def test_grundton_viertelton_genau(self):
        s, c = Schnecke(), Colliculus()
        for f in (110.0, 196.0, 330.0):
            _, f0, klar = c.periodizitaet(s(ton(f, 0.5)))
            mitte = f0[len(f0) // 4: 3 * len(f0) // 4]
            self.assertLess(abs(halbtoene(np.median(mitte[mitte > 0])) - halbtoene(f)), 0.25)

    def test_fehlender_grundton_wird_gehoert(self):
        """Wie beim Menschen: nur Obertöne 3-6 von 200 Hz, trotzdem wird 200 Hz gehört (Residualton)."""
        t = np.arange(RATE // 2) / RATE
        y = sum(np.sin(2 * np.pi * 200 * h * t) for h in range(3, 7)).astype(np.float32) * 0.05
        _, f0, _ = Colliculus().periodizitaet(Schnecke()(y))
        self.assertLess(abs(np.median(f0[f0 > 0]) - 200), 6)

    def test_luecke_10ms(self):
        n = (R.standard_normal(RATE // 2) * 0.1).astype(np.float32)
        n[4000:4160] = 0
        l = Schneckenkern().luecken(Schnecke.huellen(Schnecke()(n)))
        self.assertTrue(any(0.23 < a < 0.27 for a, _ in l))

    def test_richtung_zwei_mikrofone(self):
        y = (R.standard_normal(RATE // 2) * 0.1).astype(np.float32)
        v = 6                                         # rechts kommt 0,375 ms später -> Quelle links
        r = Olive().richtung(y, np.concatenate([np.zeros(v, np.float32), y[:-v]]))
        self.assertLess(r["winkel_grad"], -20)
        self.assertIsNone(Olive().richtung(y, None))

    def test_schreck(self):
        y = np.concatenate([np.zeros(RATE // 2), R.standard_normal(RATE // 4) * 0.8]).astype(np.float32)
        e = Hoerweg()(y)
        self.assertEqual(e["thalamus"]["nebenweg"]["art"], "knall")


class TestRinde(unittest.TestCase):
    def test_theta_rastet_ein(self):
        for f in (4.5, 6.0, 7.5):
            a = np.zeros(4000, np.float32)
            a[(np.arange(0, 4, 1 / f) * 1000).astype(int)] = 1
            s = ThetaSchwinger()
            s.laufen(a, 1000)
            self.assertLess(abs(s.f - f), 0.3)

    def test_silbentakt_gezaehlt(self):
        silben = [np.concatenate([ton(R.uniform(150, 220), 0.14), np.zeros(int(0.06 * RATE), np.float32)]) for _ in range(15)]
        e = Hoerweg()(np.concatenate(silben))
        self.assertLessEqual(abs(len(e["links"]["silben"]) - 15), 2)

    def test_frage_steigt_aussage_faellt(self):
        hw = Hoerweg()
        self.assertEqual(hw(gleit(150, 240))["rechts"]["satzmelodie"]["ende"], "steigend")
        self.assertEqual(hw(gleit(240, 150))["rechts"]["satzmelodie"]["ende"], "fallend")

    def test_melodie_intervalle(self):
        noten = [60, 64, 67, 64, 62, 60]
        y = np.concatenate([ton(440 * 2 ** ((n - 69) / 12), 0.35) for n in noten])
        m = Hoerweg()(y)["rechts"]["melodie"]
        self.assertEqual(m["intervalle"], [4, 3, -3, -2, -2])

    def test_gewoehnung(self):
        hw = Hoerweg()
        y = (R.standard_normal(RATE // 2) * 0.05).astype(np.float32)
        erst = hw(y)["thalamus"]["durchlass"]
        for _ in range(5):
            spaeter = hw(y)["thalamus"]["durchlass"]
        self.assertGreater(erst, spaeter + 0.3)
        self.assertGreater(hw(ton(300, 0.5))["thalamus"]["durchlass"], 0.9)   # Neues kommt voll durch

    def test_balken_nur_fertige_werte(self):
        b = Hoerweg()(ton(200, 0.6))["balken"]
        for teil in b.values():
            for v in teil.values():
                self.assertTrue(-1.0 <= v <= 1.0)


if __name__ == "__main__":
    unittest.main()


class TestZusammen(unittest.TestCase):
    def test_frage_nur_am_tonfall(self):
        """Ohne Fragewort, aber steigendes Ende: erst die rechte Hälfte macht daraus eine Frage."""
        hw = Hoerweg(wortfeld=lambda a, r: "Du kommst morgen")
        rate = 16000
        t = np.arange(int(1.6 * rate)) / rate
        f = 140 * 2 ** (np.clip((t - 1.0) / 0.5, 0, 1) * 6 / 12)
        ph = 2 * np.pi * np.cumsum(f) / rate
        x = sum(np.sin(k * ph) / k for k in range(1, 6)) * (0.6 + 0.4 * np.sin(2 * np.pi * 5 * t) ** 2)
        e = hw((0.1 * x).astype(np.float32), rate)
        z = e["zusammen"]
        self.assertEqual(z["satzart"], "frage")
        self.assertEqual(z["satzart_aus"], "tonfall")
        self.assertEqual(z["text_mit_ton"], "Du kommst morgen?")
