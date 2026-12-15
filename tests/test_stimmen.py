"""Wer spricht (stimmen.py): Vergleich und Lernen ohne Modell, Merkmale wie Kaldi."""
import tempfile
import unittest

import numpy as np

from true_hearing.stimmen import Stimmen, fbank


def einheit(v):
    v = np.asarray(v, np.float32)
    return v / np.linalg.norm(v)


class TestStimmen(unittest.TestCase):
    def test_fbank_form(self):
        f = fbank(np.random.default_rng(0).standard_normal(16000).astype(np.float32) * 0.1)
        self.assertEqual(f.shape, (98, 80))
        self.assertLess(abs(float(f.mean())), 1e-3)

    def test_bekannt_unbekannt_und_lernen(self):
        rng = np.random.default_rng(1)
        lukas, anna = einheit(rng.standard_normal(256)), einheit(rng.standard_normal(256))
        with tempfile.TemporaryDirectory() as d:
            s = Stimmen(d)
            s.anlernen("Lukas", lukas)
            self.assertEqual(s.erkennen(einheit(lukas + 0.3 * einheit(rng.standard_normal(256))))[0], "lukas")
            self.assertEqual(s.erkennen(anna)[0], "unbekannt_1")
            self.assertEqual(s.erkennen(einheit(anna + 0.2 * einheit(rng.standard_normal(256))))[0], "unbekannt_1")
            self.assertEqual(Stimmen(d).erkennen(lukas)[0], "lukas")        # bleibt gespeichert

    def test_nur_vermutung_zwischen_den_schwellen(self):
        rng = np.random.default_rng(2)
        lukas = einheit(rng.standard_normal(256))
        quer = einheit(rng.standard_normal(256))
        quer = einheit(quer - (quer @ lukas) * lukas)
        s = Stimmen()
        s.anlernen("lukas", lukas)
        name, wert = s.erkennen(einheit(0.6 * lukas + 0.8 * quer))       # Ähnlichkeit 0,6
        self.assertEqual(name, "lukas")
        self.assertFalse(Stimmen.sicher(name, wert))
        name, wert = s.erkennen(einheit(0.9 * lukas + 0.436 * quer))
        self.assertTrue(Stimmen.sicher(name, wert))

    def test_wahrscheinlichkeit_mit_fremd_und_vorwissen(self):
        rng = np.random.default_rng(3)
        lukas, schwester = einheit(rng.standard_normal(256)), einheit(rng.standard_normal(256))
        quer = einheit(rng.standard_normal(256))
        s = Stimmen()
        s.anlernen("lukas", lukas)
        s.anlernen("schwester", schwester)
        heiser = einheit(0.58 * lukas + 0.81 * einheit(quer - (quer @ lukas) * lukas))   # Ähnlichkeit ~0,58
        ohne = s.wahrscheinlichkeiten(heiser)
        self.assertIn("unbekannt", ohne)
        self.assertAlmostEqual(sum(ohne.values()), 1.0, places=2)
        mit = s.wahrscheinlichkeiten(heiser, {"lukas": 6.0})          # allein mit ihm, Gespräch läuft
        self.assertGreater(mit["lukas"], ohne["lukas"])
        self.assertEqual(next(iter(mit)), "lukas")


if __name__ == "__main__":
    unittest.main()
