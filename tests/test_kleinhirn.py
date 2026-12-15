"""Kleinhirn-Stufe (kleinhirn.py): Akzent auf der Fokussilbe, glatte Nahtstelle, ohne parselmouth unverändert."""
import unittest

import numpy as np

from true_hearing import kleinhirn

R = 16000


def silben(n=6, f0=200.0):
    teile = []
    for i in range(n):
        d = 0.2
        t = np.arange(int(d * R)) / R
        f = f0 * (1 - 0.03 * i)
        ph = 2 * np.pi * np.cumsum(np.full(len(t), f)) / R
        teile += [(sum(np.sin(k * ph) / k for k in range(1, 10)) * np.sin(np.pi * t / d) * 0.2), np.zeros(int(0.06 * R))]
    return np.concatenate(teile).astype(np.float32)


def f0_bei(ton, t):
    import parselmouth
    p = parselmouth.Sound(ton.astype(np.float64), sampling_frequency=R).to_pitch(time_step=0.01, pitch_floor=75)
    return p.get_value_at_time(t)


@unittest.skipUnless(kleinhirn._verfuegbar(), "parselmouth fehlt")
class TestKleinhirn(unittest.TestCase):
    def test_silben_und_betonung(self):
        self.assertEqual(kleinhirn.silben_je_wort("das ist wirklich toll"), [("das", 1), ("ist", 1), ("wirklich", 2), ("toll", 1)])
        self.assertEqual(kleinhirn.betonte_silbe("verstanden"), 1)
        self.assertEqual(kleinhirn.betonte_silbe("wirklich"), 0)

    def test_fokusakzent_hebt_die_silbe(self):
        y = silben()
        aus, info = kleinhirn.formen(y, R, "das ist wirklich sehr toll", fokus="wirklich")
        self.assertEqual(info["kerne"], 6)
        a, m, b = info["fokus_s"]
        t = m + 0.3 * (b - m)
        vorher, nachher = f0_bei(y, t), f0_bei(aus, t * kleinhirn.AKZENT_LAENGER)
        self.assertGreater(12 * np.log2(nachher / vorher), 0.7)

    def test_naht_gleicht_anfang_an(self):
        y = silben(f0=200.0)
        aus, _ = kleinhirn.formen(y, R, "a b c", anschluss=(300.0, None), tempo_an=False)
        # 7 Halbtöne Sprung -> bleibt nur der natürliche Neuansatz übrig
        self.assertLess(abs(12 * np.log2(f0_bei(aus, 0.03) / 300.0)), kleinhirn.NEUANSATZ_FREI + 0.8)
        self.assertLess(abs(12 * np.log2(f0_bei(aus, 1.14) / f0_bei(y, 1.14))), 0.5)    # später unverändert

    def test_plan_fuehrt_grundlinie_weiter(self):
        erstes, plan = kleinhirn.formen(silben(f0=220.0), R, "das ist ein satz", tempo_an=False)
        hoch = silben(f0=330.0)                      # neues Stück springt 7 Halbtöne nach oben
        aus, plan2 = kleinhirn.formen(hoch, R, "und noch mehr", anschluss=plan, tempo_an=False)
        self.assertLess(f0_bei(aus, 0.6), f0_bei(hoch, 0.6) * 2 ** (-4 / 12))    # auf die Grundlinie geholt
        self.assertIn("grund_ht", plan2)

    def test_tempo_zu_langsam_wird_gestrafft(self):
        y = silben()                                 # 6 Silben in etwa 1,2 s
        aus, info = kleinhirn.formen(y, R, "a b")    # Text sagt 2 Silben -> sehr gedehnt
        self.assertLess(len(aus), len(y) * 0.8)
        self.assertLess(info["dehnung"], 1.0)


if __name__ == "__main__":
    unittest.main()
