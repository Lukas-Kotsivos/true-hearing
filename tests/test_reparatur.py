"""Versprecher und Selbstkorrekturen (reparatur.py)."""
import unittest

from true_hearing.reparatur import bereinigen

FAELLE = [
    ("Wir treffen uns am Montag, äh, Dienstag um drei.", "Wir treffen uns am Dienstag um drei.", "Montag"),
    ("Ich hab gestern, nein, vorgestern mit Papa telefoniert.", "Ich hab vorgestern mit Papa telefoniert.", "gestern"),
    ("Kannst du mir die, ähm, die rote Tasse geben?", "Kannst du mir die rote Tasse geben?", "die"),
    ("Das kostet zwanzig, ich meine dreißig Euro.", "Das kostet dreißig Euro.", "zwanzig"),
    ("Ruf mal den Tho- den Thomas an.", "Ruf mal den Thomas an.", "den Tho"),
    ("Ich fahre nach Ham-, äh, nach Bremen.", "Ich fahre nach Bremen.", "nach Ham"),
    ("Gib mir die Schere, quatsch, den Kleber.", "Gib mir den Kleber.", "die Schere"),
    ("Es war Freitag, beziehungsweise Samstag.", "Es war Samstag.", "Freitag"),
    ("Hast du die Mail an Anna, sorry, an Lisa geschickt?", "Hast du die Mail an Lisa geschickt?", "an Anna"),
]
UNVERAENDERT = ["Nein, das stimmt nicht.", "Ich glaube nein.", "Das ist die die ich meine.",
                "Wir treffen uns am Montag, Dienstag geht nicht.", "Sie sagte nein, sorry.", "Ich mag Äpfel und Birnen."]


class TestReparatur(unittest.TestCase):
    def test_korrekturen(self):
        for text, soll, von in FAELLE:
            b, k, _ = bereinigen(text)
            self.assertEqual(b, soll, text)
            self.assertEqual(k[0]["von"], von, text)

    def test_zoegern_ist_kein_fehler(self):
        b, k, f = bereinigen("Ich war, äh, gestern im Kino.")
        self.assertEqual((b, k, f), ("Ich war gestern im Kino.", [], 1))

    def test_normale_saetze_bleiben(self):
        for text in UNVERAENDERT:
            self.assertEqual(bereinigen(text)[0], text)
            self.assertEqual(bereinigen(text)[1], [])


if __name__ == "__main__":
    unittest.main()
