"""Redet er mit mir? (adressat.py)"""
import unittest

from true_hearing.adressat import bewerten, eigenanteil


class TestAdressat(unittest.TestCase):
    def test_allein(self):
        self.assertEqual(bewerten("mach mal das licht an")["stufe"], "an_mich")

    def test_volle_runde_ohne_hinweis(self):
        self.assertEqual(bewerten("wir gehen morgen ins kino", "lukas", personen=4)["stufe"], "nicht_an_mich")

    def test_name_in_der_runde(self):
        self.assertEqual(bewerten("Anima, wie spät ist es?", "lukas", personen=4)["stufe"], "an_mich")

    def test_anderen_angesprochen(self):
        r = bewerten("jule, gib mir mal das salz", "lukas", personen=3, partner="lukas", namen=["jule", "lukas"])
        self.assertNotEqual(r["stufe"], "an_mich")

    def test_antwort_auf_ihre_frage(self):
        self.assertEqual(bewerten("ja klar", "lukas", personen=3, partner="lukas", frage_vor_s=1.2)["stufe"], "an_mich")

    def test_blick_hat_platz(self):
        ohne = bewerten("kannst du das machen", "lukas", personen=3)
        mit = bewerten("kannst du das machen", "lukas", personen=3, blick=True)
        self.assertEqual(ohne["stufe"], "unklar")
        self.assertEqual(mit["stufe"], "an_mich")

    def test_eigenanteil(self):
        self.assertGreater(eigenanteil("das wetter ist heute schön", "Ich finde, das Wetter ist heute schön."), 0.9)
        self.assertLess(eigenanteil("wo ist der schlüssel", "Das Wetter ist heute schön."), 0.3)

    def test_hinweis_von_aussen(self):
        self.assertEqual(bewerten("Ey Anima, meine Schwester redet gerade mit dir", "lukas", 3)["hinweis"], "andere")
        r = bewerten("ey, ich rede gerade mit dir", "jule", personen=3)
        self.assertEqual((r["stufe"], r["hinweis"]), ("an_mich", "ich"))
        self.assertEqual(bewerten("ich rede nicht mit dir", "jule", 3)["stufe"], "nicht_an_mich")

    def test_gelernt_und_naeher(self):
        basis = bewerten("kannst du das machen", "jule", personen=3)["wert"]
        self.assertGreater(bewerten("kannst du das machen", "jule", personen=3, gewoehnung=0.15)["wert"], basis)
        self.assertGreater(bewerten("kannst du das machen", "jule", personen=3, naeher_db=5)["wert"], basis)


if __name__ == "__main__":
    unittest.main()
