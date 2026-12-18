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


class ScheinStrom:
    """Fortlaufendes Schein-Wortfeld: hinkt 0,5 s hinterher, liefert die Wörter nach gehörter Zeit."""
    verzoegerung_ms = 320

    def __init__(self, melden):
        self.melden, self.n, self.gehoert_bis = melden, 0, 0.0

    def hinein(self, r):
        self.n += len(r)
        self.gehoert_bis = max(0.0, self.n / R - 0.5)
        k = min(len(WOERTER), int(self.gehoert_bis / 1.9 * len(WOERTER) + 0.5))
        self.melden({"text": " ".join(WOERTER[:k]) + ("." if k == len(WOERTER) else " "),
                     "roh": " ".join(WOERTER[:k]) + ("." if k == len(WOERTER) else " "), "gehoert_bis_s": self.gehoert_bis})

    def schluss(self):
        pass


class TestStromFortlaufend(unittest.TestCase):
    def test_los_vor_ende_und_ende_mit_text(self):
        m = []
        s = HoerStrom(strom=ScheinStrom, melden=m.append)
        y = np.concatenate([np.zeros(int(0.7 * R), np.float32), stimme(), np.zeros(R, np.float32)])
        y = y + np.random.default_rng(2).standard_normal(len(y)).astype(np.float32) * 0.001
        for i in range(0, len(y), 320):
            s.hinein(y[i:i + 320])
        arten = [x["art"] for x in m]
        self.assertIn("los", arten)
        self.assertIn("sinn_klar", arten)
        ende = [x for x in m if x["art"] == "ende"]
        self.assertTrue(ende and ende[0]["text"].startswith("ich hab heute"))
        self.assertNotIn("ueberlastet", ende[0])
        self.assertLess(arten.index("los"), arten.index("ende"))

    def _ende_lauf(self, eigen_text=None):
        m = []
        s = HoerStrom(strom=ScheinStrom, melden=m.append)
        y = np.concatenate([np.zeros(int(0.7 * R), np.float32), stimme(), np.zeros(R, np.float32)])
        y = y + np.random.default_rng(2).standard_normal(len(y)).astype(np.float32) * 0.001
        for i in range(0, len(y), 320):
            if i == int(0.3 * R) // 320 * 320 and eigen_text:
                s.selbst_spricht(True, eigen_text)             # Anima hat gerade das gesagt, jetzt hallt es nach
                s.selbst_spricht(False)
            s.hinein(y[i:i + 320])
        return m

    def test_stummes_wortfeld_nimmt_die_nachpruefung(self):
        """Probe 17.12.: fortlaufendes Wortfeld lieferte nach dem Start nichts, die genaue Nachprüfung hatte den
        Wortlaut schon vor dem Ende. Dann darf "ende" nicht leer sein."""
        class Stumm(ScheinStrom):
            def hinein(self, r):
                self.n += len(r)
                self.gehoert_bis = max(0.0, self.n / R - 0.3)
                self.melden({"text": "", "roh": "", "gehoert_bis_s": self.gehoert_bis})
        m = []
        s = HoerStrom(strom=Stumm, melden=m.append, genau=lambda ton, rate: "Hey Anima, wie geht's dir?",
                      hintergrund=False)
        y = np.concatenate([np.zeros(int(0.7 * R), np.float32), stimme(), np.zeros(4 * R, np.float32)])
        y = y + np.random.default_rng(2).standard_normal(len(y)).astype(np.float32) * 0.001
        for i in range(0, len(y), 320):
            s.hinein(y[i:i + 320])
        ende = [x for x in m if x["art"] == "ende"]
        self.assertTrue(ende)
        self.assertEqual(ende[0]["text"], "Hey Anima, wie geht's dir?")
        self.assertNotIn("ueberlastet", ende[0])

    def test_spaetes_wortfeld_ergaenzt_einmal_statt_buchstabenweise(self):
        """Probe 17.12.: Wortfeld hinkte nach Überlastung Sekunden hinterher, danach kam Buchstabe für Buchstabe
        ein "ende_ergaenzt". Jetzt erst, wenn es den Beitrag ganz gehört hat."""
        satz = " ".join(WOERTER) + "."
        class Spaet(ScheinStrom):
            def hinein(self, r):
                self.n += len(r)
                self.gehoert_bis = max(0.0, self.n / R - 8.0)
                k = min(len(satz), int(self.gehoert_bis / 1.9 * len(satz)))
                self.melden({"text": satz[:k], "roh": satz[:k], "gehoert_bis_s": self.gehoert_bis})

            def schluss(self):                                  # wie WortStrom: Rest abarbeiten, Stück für Stück
                for _ in range(int(9 * R / 320)):
                    self.hinein(np.zeros(320, np.float32))
        m = []
        s = HoerStrom(strom=Spaet, melden=m.append, hintergrund=False)
        y = np.concatenate([np.zeros(int(0.7 * R), np.float32), stimme(), np.zeros(12 * R, np.float32)])
        y = y + np.random.default_rng(2).standard_normal(len(y)).astype(np.float32) * 0.001
        for i in range(0, len(y), 320):
            s.hinein(y[i:i + 320])
        import time
        time.sleep(1.0)                                         # schluss() läuft im Hintergrund
        erg = [x for x in m if x["art"] == "ende_ergaenzt"]
        self.assertEqual(len(erg), 1, [x["text"] for x in erg])
        self.assertEqual(erg[0]["text"], satz)

    def test_allein_ist_alles_an_sie(self):
        ende = [x for x in self._ende_lauf() if x["art"] == "ende"]
        self.assertEqual(ende[0]["quelle"], "aussen")
        self.assertEqual(ende[0]["angesprochen"]["stufe"], "an_mich")

    def test_eigenes_echo_ist_kein_redebeitrag(self):
        m = self._ende_lauf(" ".join(WOERTER) + ".")
        arten = [x["art"] for x in m]
        self.assertIn("eigen", arten)
        self.assertNotIn("ende", arten)

    def test_schwester_redet_mit_dir_holt_nach(self):
        m = []
        s = HoerStrom(strom=ScheinStrom, melden=m.append)
        s.zeit_s = 10.0
        s.letzte_enden = [(5.0, "schwester", "wie war dein tag", "nicht_an_mich"), (9.0, "lukas", "x", "an_mich")]
        s._hinweis_folgen(None, "lukas", "Anima, meine Schwester redet gerade mit dir")
        n = [x for x in m if x["art"] == "nachholen"]
        self.assertEqual(n[0]["text"], "wie war dein tag")
        self.assertEqual(s.partner, "schwester")
        self.assertGreater(s.gewoehnung["schwester"], 0)


class TestUeberlappung(unittest.TestCase):
    def _lauf(self, stimm_s):
        m = []
        s = HoerStrom(schnell=schein, melden=m.append, hintergrund=False)
        rausch = lambda n: np.random.default_rng(3).standard_normal(n).astype(np.float32) * 0.001
        s.hinein(rausch(R))                                   # Grundrauschen lernen
        s.selbst_spricht(True)
        teile = [silbe(0.18) * 4 for _ in range(int(stimm_s / 0.18))]
        y = np.concatenate(teile + [np.zeros(int(0.5 * R), np.float32)])
        y = y + rausch(len(y))
        for i in range(0, len(y), 320):
            s.hinein(y[i:i + 320])
        return [x["art"] for x in m]

    def test_dazwischen_bei_laengerem_reden(self):
        arten = self._lauf(1.0)
        self.assertIn("dazwischen", arten)
        self.assertNotIn("rueckmeldung", arten)

    def test_kurzes_mhm_ist_rueckmeldung(self):
        arten = self._lauf(0.18)
        self.assertIn("rueckmeldung", arten)
        self.assertNotIn("dazwischen", arten)

    def _echo_lauf(self, er_redet, verz=0.1, pakete=False, gemeldet_spaeter=0.0):
        m = []
        s = HoerStrom(schnell=schein, melden=m.append, hintergrund=False)
        rausch = lambda n: np.random.default_rng(4).standard_normal(n).astype(np.float32) * 0.001
        s.hinein(rausch(R))
        zf = np.random.default_rng(7)   # wie echte Rede: Silben und Pausen verschieden lang und laut
        sie = np.concatenate([np.concatenate([silbe(float(zf.uniform(0.1, 0.3))) * float(zf.uniform(4, 10)),
                                              np.zeros(int(zf.uniform(0.02, 0.25) * R), np.float32)]) for _ in range(16)])
        s.selbst_spricht(True, "das ist ein langer satz von mir")
        if pakete:      # wie die Chatseite: viele kleine Pakete, alle vorab eingeplant (ab_s in der Zukunft)
            p = int(0.15 * R)
            for k in range(0, len(sie), p):
                s.eigenton(sie[k:k + p], k / R + gemeldet_spaeter)
        else:
            s.eigenton(sie)
        echo = np.concatenate([np.zeros(int(verz * R), np.float32), 0.3 * sie])          # Lautsprecher-Echo, verz s später
        y = echo + rausch(len(echo))
        if er_redet:
            er = np.concatenate([silbe(0.2, 220.0) * 30 for _ in range(6)])
            ab = int(max(1.5, verz + 1.0) * R)                  # er redet, wenn Animas Echo schon läuft
            y[ab:ab + len(er)] += er[: len(y) - ab]
        for i in range(0, len(y), 320):
            s.hinein(y[i:i + 320])
        return [x["art"] for x in m]

    def test_eigenes_echo_ist_kein_dazwischen(self):
        self.assertNotIn("dazwischen", self._echo_lauf(False))

    def test_spaetes_echo_in_paketen_ist_kein_dazwischen(self):
        # Abspielpuffer, Netz, Uhren: das Echo kommt bis zu Sekunden nach dem gemeldeten Abspielbeginn
        for verz in (0.6, 1.5, 2.5):
            self.assertNotIn("dazwischen", self._echo_lauf(False, verz=verz, pakete=True), verz)
            self.assertIn("dazwischen", self._echo_lauf(True, verz=verz, pakete=True), verz)

    def test_frueheres_echo_ist_kein_dazwischen(self):
        # Uhren laufen andersherum auseinander: gemeldet 0,5 s später, als es wirklich spielt
        self.assertNotIn("dazwischen", self._echo_lauf(False, verz=0.0, pakete=True, gemeldet_spaeter=0.5))
        self.assertIn("dazwischen", self._echo_lauf(True, verz=0.0, pakete=True, gemeldet_spaeter=0.5))

    def test_dazwischen_trotz_echo(self):
        self.assertIn("dazwischen", self._echo_lauf(True))

    def _zwei_aeusserungen(self, verz1, verz2, stoerung=None, falsch_gemerkt=0):
        """Zwei Redebeiträge nacheinander; die Verzögerung ändert sich dazwischen (Live 16.12.: gemerkte
        Verzögerung lag in der neuen Äußerung Sekunden daneben)."""
        m = []
        s = HoerStrom(schnell=schein, melden=m.append, hintergrund=False)
        rausch = lambda n: np.random.default_rng(4).standard_normal(n).astype(np.float32) * 0.001
        s.hinein(rausch(R))
        for nr, (seed, verz) in enumerate(((7, verz1), (9, verz2))):
            zf = np.random.default_rng(seed)
            sie = np.concatenate([np.concatenate([silbe(float(zf.uniform(0.1, 0.3))) * float(zf.uniform(4, 10)),
                                                  np.zeros(int(zf.uniform(0.02, 0.25) * R), np.float32)])
                                  for _ in range(20)])
            if nr == 1 and falsch_gemerkt and s.echo_d is not None:
                s.echo_d += falsch_gemerkt                       # wie live: gemerkte Verzögerung liegt daneben
            s.selbst_spricht(True, "satz")
            p = int(0.15 * R)
            for k in range(0, len(sie), p):
                s.eigenton(sie[k:k + p], k / R)
            y = np.concatenate([np.zeros(int(verz * R), np.float32), 0.3 * sie])
            y = y + rausch(len(y))
            if nr == 1 and stoerung is not None:
                ab = int(0.8 * R)
                y[ab:ab + len(stoerung)] += stoerung[: len(y) - ab]
            n0 = len(m)
            for i in range(0, len(y), 320):
                s.hinein(y[i:i + 320])
            s.selbst_spricht(False)
            s.hinein(rausch(6 * R))                          # Pause: die nächste Antwort ist eine neue Äußerung
        return [x["art"] for x in m[n0:]]

    def test_neue_aeusserung_mit_anderer_verzoegerung_ist_kein_dazwischen(self):
        self.assertNotIn("dazwischen", self._zwei_aeusserungen(0.3, 1.8))
        self.assertNotIn("dazwischen", self._zwei_aeusserungen(1.6, 0.2))
        arten = self._zwei_aeusserungen(0.3, 0.3, falsch_gemerkt=200)
        self.assertNotIn("dazwischen", arten)
        self.assertNotIn("rueckmeldung", arten)                 # alter Stand: Animas eigenes Echo als "mhm" gezählt

    def test_lautes_dazwischen_auch_vor_der_bestaetigung(self):
        er = np.concatenate([silbe(0.2, 220.0) * 30 for _ in range(6)])
        self.assertIn("dazwischen", self._zwei_aeusserungen(0.3, 1.8, er))

    def test_husten_waehrend_ihr_echo_laeuft_ist_kein_dazwischen(self):
        h = np.concatenate([husten(0.4, 11) * 3, np.zeros(int(0.1 * R), np.float32), husten(0.35, 12) * 3])
        self.assertNotIn("dazwischen", self._zwei_aeusserungen(0.3, 0.3, h))
        self.assertNotIn("dazwischen", self._zwei_aeusserungen(0.3, 1.8, h))
        self.assertNotIn("dazwischen", self._zwei_aeusserungen(0.3, 0.3, h, falsch_gemerkt=200))


def husten(d=0.3, seed=5):
    """Hustenstoß: plötzlicher, breitbandiger Rauschstoß ohne Obertöne, schnell abklingend."""
    n = int(d * R)
    x = np.random.default_rng(seed).standard_normal(n)
    f = np.fft.rfftfreq(n, 1 / R)
    x = np.fft.irfft(np.fft.rfft(x) * ((f > 200) & (f < 5000)), n)
    return (x / np.abs(x).max() * 0.3 * np.exp(-np.arange(n) / (0.08 * R))).astype(np.float32)


class TestHusten(unittest.TestCase):
    def test_husten_nach_satz_ist_kein_weiter_und_kein_zweites_ende(self):
        m = []
        s = HoerStrom(schnell=schein, melden=m.append, hintergrund=False)
        rausch = lambda n: np.random.default_rng(6).standard_normal(n).astype(np.float32) * 0.001
        y = np.concatenate([np.zeros(int(0.5 * R), np.float32), stimme(), husten(), np.zeros(int(0.4 * R), np.float32),
                            husten(0.25, 7), np.zeros(int(1.5 * R), np.float32)])
        y = y + rausch(len(y))
        for i in range(0, len(y), 320):
            s.hinein(y[i:i + 320])
        arten = [x["art"] for x in m]
        self.assertIn("husten", arten)
        self.assertEqual(arten.count("ende"), 1)
        self.assertNotIn("weiter", arten)

    def test_husten_beim_sprechen_ist_kein_dazwischen(self):
        m = []
        s = HoerStrom(schnell=schein, melden=m.append, hintergrund=False)
        rausch = lambda n: np.random.default_rng(6).standard_normal(n).astype(np.float32) * 0.001
        s.hinein(rausch(R))
        s.selbst_spricht(True)
        y = np.concatenate([husten(0.45), np.zeros(int(0.1 * R), np.float32), husten(0.4, 8), np.zeros(R, np.float32)])
        y = y + rausch(len(y))
        for i in range(0, len(y), 320):
            s.hinein(y[i:i + 320])
        self.assertNotIn("dazwischen", [x["art"] for x in m])


def aeh(d=0.45, f0=120.0):
    """Gefülltes Zögern: gleichbleibender Vokal (Formanten wie "ä"), leichtes Zittern der Tonhöhe."""
    t = np.arange(int(d * R)) / R
    ph = 2 * np.pi * (f0 * t + 3 * np.sin(2 * np.pi * 4 * t) / (2 * np.pi * 4))
    quelle = sum(np.sin(k * ph) / k for k in range(1, 30))
    f = np.fft.rfftfreq(len(quelle), 1 / R)
    huelle = sum(1 / (1 + ((f - F) / 80) ** 2) for F in (550, 1800, 2500))
    y = np.fft.irfft(np.fft.rfft(quelle) * huelle, len(quelle))
    return (y / np.abs(y).max() * 0.1 * np.sin(np.pi * t / d) ** 0.3).astype(np.float32)


class TestZoegern(unittest.TestCase):
    def test_aeh_erkannt_und_haelt(self):
        m = []
        s = HoerStrom(schnell=schein, melden=m.append, hintergrund=False)
        y = np.concatenate([np.zeros(R // 2)] + [silbe(0.18) for _ in range(5)] + [aeh(), np.zeros(int(0.6 * R))]
                           + [silbe(0.18) for _ in range(4)] + [np.zeros(R)]).astype(np.float32)
        y += np.random.default_rng(0).standard_normal(len(y)).astype(np.float32) * 0.001
        for i in range(0, len(y), 320):
            s.hinein(y[i:i + 320])
        arten = [x["art"] for x in m]
        self.assertEqual(arten.count("zoegern"), 1)
        halten = [x for x in m if x["art"] == "halten"]
        self.assertTrue(halten and "aeh_ton" in halten[0]["gruende"])
        self.assertLess(arten.index("halten"), arten.index("ende"))


if __name__ == "__main__":
    unittest.main()


class TestBerichtigt(unittest.TestCase):
    def test_eigene_berichtigung_wirkt_sofort(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            s = HoerStrom(strom=ScheinStrom, melden=lambda e: None, anpassung_ordner=d)
            name, u = s.berichtigt("ich war heute beim Ahnung", "ich war heute beim Anime", name="lukas")
            self.assertEqual(name, "lukas")
            self.assertEqual(u, [{"wort": "ahnung", "vorschlag": "Anime"}])
            text, angewandt = s._anpassungen["lukas"].anwenden("das war Ahnung pur")
            self.assertEqual(text, "das war Anime pur")

    def test_ohne_person_nichts_gelernt(self):
        s = HoerStrom(strom=ScheinStrom, melden=lambda e: None)
        self.assertEqual(s.berichtigt("a b", "a c")[1], [])


class TestAnpassungNurFuerDiePerson(unittest.TestCase):
    def test_fremde_stimme_lernt_nicht_fuer_lukas(self):
        from true_hearing.anpassung import SprecherAnpassung
        s = HoerStrom(strom=ScheinStrom, melden=lambda e: None, anpassung=SprecherAnpassung("lukas"))
        self.assertTrue(s._anpassung_passt())
        s.sprecher = "unbekannt_1"
        self.assertFalse(s._anpassung_passt())
        s.sprecher = "lukas"
        self.assertTrue(s._anpassung_passt())


class TestEigeneStimmeDurchEfferenz(unittest.TestCase):
    def test_fuellwort_waehrend_sie_spricht_ist_sie(self):
        from true_hearing.stimmen import Stimmen
        st = Stimmen()
        rng = np.random.default_rng(1)
        lukas = rng.standard_normal(16); lukas /= np.linalg.norm(lukas)
        st.anlernen("lukas", lukas)
        s = HoerStrom(strom=ScheinStrom, melden=lambda e: None, stimmen=(lambda ton, rate: v, st))
        s.selbst = True
        v = rng.standard_normal(16); v /= np.linalg.norm(v)            # kurzes "Hmmm": unsicherer Abdruck
        self.assertEqual(s._efferenz_erklaert(0, v, {"unbekannt": 1.0}, st), ("anima", 0.0))
        # auch wenn Animas Echo wie Lukas klingt: solange niemand über dieses Echo hinaus dazwischenredet, ist es Anima
        self.assertEqual(s._efferenz_erklaert(1, lukas, {"lukas": 0.99}, st)[0], "anima")
        s.dazwischen_gemeldet = True
        self.assertIsNone(s._efferenz_erklaert(2, v, {"unbekannt": 1.0}, st))
