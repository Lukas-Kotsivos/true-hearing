"""Unsichere Wörter und Einstellen auf eine Person (anpassung.py)."""
import os
import tempfile
import unittest

from true_hearing.anpassung import SprecherAnpassung, unterschiede


class TestAnpassung(unittest.TestCase):
    def test_unsicher_nur_inhaltswoerter(self):
        self.assertEqual(unterschiede("ruf mal den Tomas an", "Ruf mal den Thomas an."),
                         [{"wort": "tomas", "vorschlag": "Thomas"}])
        self.assertEqual(unterschiede("ich hab Zeit", "Ich habe Zeit."), [])
        self.assertEqual(unterschiede("in Hannover Linden", "in Hannover-Linden"), [])

    def test_lernt_erst_nach_zwei_berichtigungen_und_merkt_es_sich(self):
        with tempfile.TemporaryDirectory() as d:
            a = SprecherAnpassung("Lukas", d)
            u = unterschiede("ruf mal den Tomas an", "Ruf mal den Thomas an.")
            a.lernen(u)
            self.assertEqual(a.anwenden("Tomas kommt.")[0], "Tomas kommt.")
            a.lernen(u)
            self.assertEqual(a.anwenden("Tomas kommt.")[0], "Thomas kommt.")
            b = SprecherAnpassung("Lukas", d)                     # neues Gespräch, gleiche Person
            self.assertEqual(b.anwenden("tomas kommt")[0], "Thomas kommt")
            self.assertEqual(SprecherAnpassung("Anna", d).anwenden("Tomas")[0], "Tomas")
            self.assertTrue(os.path.exists(os.path.join(d, "lukas.json")))


if __name__ == "__main__":
    unittest.main()
