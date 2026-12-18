import pytest
"""Nachgebaute Hörrinde: Laute, Wettbewerb der Wörter, Vorhersage (ohne gelerntes Netz)."""
import unittest

from true_hearing.hoerrinde.laute import aussprache, satz_zu_zeichen, NR, GRENZE
from true_hearing.hoerrinde.kohorte import Wortschatz, Kohorte, ersatz_kosten

WOERTER = {"heute": 500, "hätte": 300, "hat": 2000, "gemacht": 200, "gedacht": 150, "gucken": 20, "gute": 300,
           "gut": 900, "wochenende": 50, "woche": 100, "wochen": 80, "film": 60, "am": 3000, "einen": 2000}


class TestLaute(unittest.TestCase):
    def test_aussprache(self):
        self.assertEqual(aussprache("Straße"), ["S", "t", "r", "a", "s", "@"])
        self.assertEqual(aussprache("machen"), ["m", "a", "x", "@", "n"])
        self.assertEqual(aussprache("ich"), ["i", "C"])

    def test_wortgrenzen(self):
        z = satz_zu_zeichen("wie geht")
        self.assertEqual(z.count(NR[GRENZE]), 2)

    def test_aehnliche_laute_kosten_weniger(self):
        self.assertLess(ersatz_kosten("b", "p"), ersatz_kosten("b", "s"))


class TestKohorte(unittest.TestCase):
    def setUp(self):
        self.ws = Wortschatz(WOERTER)
        self.k = Kohorte(self.ws)

    def test_wort_vor_seinem_ende(self):
        r = self.k.bewerten(aussprache("wochenende")[:6], False)
        self.assertEqual(r[0][0], "wochenende")

    def test_verhoerter_laut_schliesst_nicht_aus(self):
        r = self.k.bewerten(["k", "@", "m", "a", "x", "t"], True)     # "gemacht" mit k statt g
        self.assertEqual(r[0][0], "gemacht")

    def test_vorhersage_von_oben(self):
        gehoert = ["g", "u", "k", "@"]                                # "gucken" ohne n, klingt nach "gute"
        ohne = self.k.bewerten(gehoert, True)[0][0]
        mit = self.k.bewerten(gehoert, True, erwartet={"gucken": 0.5})[0][0]
        self.assertEqual(ohne, "gute")
        self.assertEqual(mit, "gucken")

    def test_wortfolge_gelernt(self):
        self.ws.saetze_lernen("Sollen wir einen Film gucken? Lass uns einen Film gucken.", gewicht=1000)
        self.assertEqual(self.k.bewerten(["g", "u", "k", "@"], True, vorher="film")[0][0], "gucken")


if __name__ == "__main__":
    unittest.main()


class TestNeuesWort(unittest.TestCase):
    def test_unbekanntes_wort_wird_erkannt_und_gelernt(self):
        ws = Wortschatz(WOERTER)
        k = Kohorte(ws)
        laute = ["k", "a", "r", "a", "f", "e", "l"]                   # "Karafel": nie gehört
        _, abw = k.bewerten(laute, True, abweichung=True)
        self.assertGreater(abw, 0.35)                                 # passt zu keinem bekannten Wort
        name = ws.neues_wort(laute)
        r, abw2 = k.bewerten(laute, True, abweichung=True)
        self.assertEqual(r[0][0], name)                               # nach einmal Hören erkannt
        self.assertLess(abw2, 0.05)
        r, _ = k.bewerten(["g", "a", "r", "a", "f", "e", "l"], True, abweichung=True)
        self.assertEqual(r[0][0], name)                               # auch leicht anders ausgesprochen


def test_netz_stueckweise_gleich_wie_am_stueck():
    torch = pytest.importorskip("torch")
    from true_hearing.hoerrinde.merkmale import netz_bauen
    torch.manual_seed(0)
    n = netz_bauen().eval()
    x = torch.randn(1, 103, 128)
    with torch.no_grad():
        ganz, _, _ = n(x)
        z, teile = None, []
        for a, b in [(0, 1), (1, 4), (4, 9), (9, 10), (10, 37), (37, 38), (38, 80), (80, 103)]:
            l, _, z = n.strom(x[:, a:b], z)
            teile.append(l)
    stueckweise = torch.cat(teile, 1)
    assert ganz.shape[1] == 52 and stueckweise.shape == ganz.shape
    assert float((ganz - stueckweise).abs().max()) < 1e-5
