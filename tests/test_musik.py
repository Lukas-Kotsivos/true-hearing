import unittest
import numpy as np

from true_hearing import Hoerweg
from true_hearing.musik import Melodiegedaechtnis, form_aus_noten
from true_hearing.musik.bekannte_lieder import LIEDER
from true_hearing.signal import RATE


def summen(noten, dauer, schlag_s=0.33):
    teile = []
    for h, d in zip(noten, dauer):
        t = np.arange(int(RATE * d * schlag_s)) / RATE
        ph = 2 * np.pi * np.cumsum(440 * 2 ** ((h - 69) / 12) * (1 + 0.005 * np.sin(2 * np.pi * 5 * t))) / RATE
        teile += [0.15 * (np.sin(ph) + 0.3 * np.sin(2 * ph)) * np.minimum(1, np.minimum(t / 0.03, (t[-1] - t + 1e-3) / 0.04)),
                  np.zeros(int(0.03 * RATE))]
    return np.concatenate(teile).astype(np.float32)


class TestMelodiegedaechtnis(unittest.TestCase):
    def test_andere_tonart_und_tempo(self):
        mg = Melodiegedaechtnis()
        l = LIEDER["Ode an die Freude"]
        n = np.array(l["noten"][:10]) - 5          # tiefer
        d = np.array(l["dauer"][:10]) * 1.7        # langsamer
        self.assertEqual(mg.erkennen(form_aus_noten(n, d))["erkannt"], "Ode an die Freude")

    def test_ab_mitte_des_lieds(self):
        mg = Melodiegedaechtnis()
        l = LIEDER["Bruder Jakob"]
        r = mg.erkennen(form_aus_noten(np.array(l["noten"][14:24]) + 3, l["dauer"][14:24]))
        self.assertEqual(r["erkannt"], "Bruder Jakob")
        self.assertTrue(len(r["erwartung_schritte"]) > 0)

    def test_text_hilft_beim_singen(self):
        mg = Melodiegedaechtnis()
        r = mg.erkennen({"schritte": [], "rhythmus": []}, text="hänschen klein ging allein")
        self.assertEqual(r["erkannt"], "Hänschen klein")

    def test_lernen(self):
        mg = Melodiegedaechtnis(startwissen=False)
        form = form_aus_noten([60, 67, 65, 64, 62, 72, 67], [1, 1, .5, .5, .5, 2, 1])
        mg.lernen("Eigenes Lied", form)
        self.assertEqual(mg.erkennen(form_aus_noten([62, 69, 67, 66, 64, 74, 69], [1, 1, .5, .5, .5, 2, 1]))["erkannt"], "Eigenes Lied")

    def test_gesummt_durch_den_hoerweg(self):
        hw = Hoerweg(musikgedaechtnis=Melodiegedaechtnis())
        l = LIEDER["Alle meine Entchen"]
        e = hw(summen(np.array(l["noten"][:11]) - 3, l["dauer"][:11]))
        self.assertEqual(e["rechts"]["lied"]["erkannt"], "Alle meine Entchen")


if __name__ == "__main__":
    unittest.main()
