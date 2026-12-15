"""Fortlaufendes Hören mit einem Schein-Wortfeld (ohne Modell)."""
import unittest
import numpy as np

from true_hearing.strom import HoerStrom

R = 16000
WOERTER = "ich hab heute richtig gut geschlafen".split()


def silbe(d, f_ende=150.0):
    t = np.arange(int(d * R)) / R
    f = 150 + (f_ende - 150) * t / d
    ph = 2 * np.pi * np.cumsum(f) / R
    return (sum(np.sin(k * ph) / k for k in range(1, 8)) * np.sin(np.pi * t / d) ** 0.5 * 0.1).astype(np.float32)


def stimme():
    teile = []
    for _ in range(8):
        teile += [silbe(0.18), np.zeros(int(0.03 * R), np.float32)]
    teile += [silbe(0.3, 100.0), np.zeros(int(1.2 * R), np.float32)]
    y = np.concatenate(teile)
    return y + np.random.default_rng(1).standard_normal(len(y)).astype(np.float32) * 0.001


def schein(ton, rate):
    return " ".join(WOERTER[:int(len(ton) / rate / 1.9 * len(WOERTER) + 0.5)])


class TestStrom(unittest.TestCase):
    def test_woerter_vor_dem_ende_und_ende_erkannt(self):
        m = []
        s = HoerStrom(schnell=schein, melden=m.append, hintergrund=False)
        y = stimme()
        for i in range(0, len(y), 320):
            s.hinein(y[i:i + 320])
        arten = [x["art"] for x in m]
        self.assertIn("wort", arten)
        self.assertLess(arten.index("wort"), arten.index("phrase"))   # Wörter kommen vor dem Phrasen-Ende
        ende = [x for x in m if x["art"] == "ende"][0]
        self.assertTrue(ende["sicher"])                                # Satz zu und Ton fällt
        self.assertLessEqual(ende["nach_pause_s"], 0.4)

    def test_weiter_nach_ende(self):
        m = []
        s = HoerStrom(schnell=schein, melden=m.append, hintergrund=False)
        y = np.concatenate([stimme(), stimme()[:R]])
        for i in range(0, len(y), 320):
            s.hinein(y[i:i + 320])
        self.assertIn("weiter", [x["art"] for x in m])


if __name__ == "__main__":
    unittest.main()
