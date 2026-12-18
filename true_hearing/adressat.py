"""Ich, du, die anderen: kommt das von mir selbst, und redet er mit mir?

Im Gehirn:
- Eigene Stimme: Beim Sprechen schickt die Sprechplanung eine Kopie des geplanten Lauts an die Hörrinde
  ("Efferenzkopie"). Passt das Gehörte zur Vorhersage, wird es gedämpft und als "ich" markiert (N1-Dämpfung,
  Whitford 2017). Innere Sprache läuft nie über das Ohr. Hier schickt die Sprechseite den Text, den Anima
  gerade sagt, und den eigenen Stimmabdruck: beides ist die Vorhersage.
- Angesprochen sein: Menschen entscheiden das aus mehreren Hinweisen zugleich: der eigene Name (er zieht die
  Aufmerksamkeit auch aus fremden Gesprächen, Cocktailparty-Effekt), Blick, wer zuletzt mit wem sprach,
  ob man gerade etwas gefragt hat, wie viele im Raum sind (Jovanovic 2006: 77 % ohne Blick, 83 % mit;
  Sprachmodelle allein raten schlecht). Darum zählt hier jeder Hinweis einzeln mit Gewicht; der Blick hat
  einen festen Platz, wiegt aber 0, solange keine Kamera ihn liefert.

wert >= 0.7: an mich. 0.4 bis 0.7: unklar (kurz hinsehen, "hm?" oder nachfragen). Unter 0.4: nicht an mich
(zuhören, nicht antworten). Ob der Inhalt zu Anima passt, entscheidet die Denkseite (Testbench), nicht das Ohr.
"""
import re

SELBST = "anima"
AN_MICH, UNKLAR = 0.7, 0.4
_WORT = re.compile(r"[a-zäöüß]+")
_DU = {"du", "dir", "dich", "dein", "deine", "deinen", "deinem", "deiner", "kannst", "hast", "bist", "willst", "weißt"}


_FUELL = r"(?:doch |gerade |grad |grade |jetzt |die ganze zeit |schon )*"
# Ausdrücklicher Hinweis von außen (wie ein Mensch, dem man sagt "ich rede mit dir!"): geht vor allen anderen Hinweisen
_ICH = re.compile(r"\b(ich (rede|spreche|red|sprech) " + _FUELL + r"(mit dir|zu dir|dich an)|ich mein(e)? " + _FUELL +
                  r"dich|du bist gemeint|(das|die frage) (war|ist|ging) (für|an) dich|hörst du (mir )?(überhaupt )?zu)\b")
_NICHT = re.compile(r"\b(ich (rede|spreche) nicht mit dir|nicht mit dir|du bist nicht gemeint|nicht du|"
                    r"das (war|ist) nicht (für|an) dich)\b")
_ANDERE = re.compile(r"\b(?:meine |mein |die |der |unsere |unser )?(\w+) (redet|spricht|meint|fragt) " + _FUELL +
                     r"(mit dir|zu dir|dich)\b")


def hinweis(text):
    """Sagt jemand ausdrücklich, wer gemeint ist? -> ("ich"|"nicht"|"andere", wort) oder (None, None)."""
    t = " ".join(woerter(text))
    if _NICHT.search(t):
        return "nicht", None
    m = _ANDERE.search(t)
    if m and m.group(1) not in ("ich", "er", "sie", "es", "man", "keiner", "niemand"):
        return "andere", m.group(1)
    if _ICH.search(t):
        return "ich", None
    return None, None


def woerter(text):
    return _WORT.findall((text or "").lower())


def eigenanteil(gehoert, eigen):
    """Wie viel des Gehörten steht im Text, den Anima selbst gerade sagt (0..1)?"""
    g, e = woerter(gehoert), set(woerter(eigen))
    if not g or not e:
        return 0.0
    return sum(w in e for w in g) / len(g)


def bewerten(text, sprecher=None, personen=1, partner=None, frage_vor_s=None, blick=None,
             namen=(), selbst=SELBST, gewoehnung=0.0, naeher_db=None):
    """-> {"wert", "stufe", "gruende"}.
    sprecher: wer spricht (Stimmabdruck), personen: wie viele Stimmen in der letzten Minute (ohne Anima),
    partner: mit wem Anima zuletzt sprach, frage_vor_s: vor wie vielen Sekunden Anima selbst etwas gefragt hat,
    blick: True/False/None (sieht Anima an / sieht weg / unbekannt), namen: andere bekannte Namen,
    gewoehnung: gelernt aus Hinweisen ("ich rede mit dir"), naeher_db: so viel lauter als sonst bei dieser Stimme
    (näher am Mikrofon oder zu Anima gedreht)."""
    art, _ = hinweis(text)
    if art == "ich":
        return {"wert": 1.0, "stufe": "an_mich", "gruende": ["sagt ausdrücklich, dass ich gemeint bin"], "hinweis": "ich"}
    if art == "nicht":
        return {"wert": 0.05, "stufe": "nicht_an_mich", "gruende": ["sagt, dass ich nicht gemeint bin"], "hinweis": "nicht"}
    if art == "andere":
        return {"wert": 0.9, "stufe": "an_mich", "gruende": ["sagt mir, dass jemand anderes mit mir redet"],
                "hinweis": "andere"}
    w = woerter(text)
    gruende = []
    wert = 0.8 if personen <= 1 else 0.3                       # allein mit Anima: fast alles ist an Anima gerichtet
    gruende.append("allein mit mir" if personen <= 1 else f"{personen} Stimmen im Raum")
    if selbst in w:
        wert += 0.45 if w.index(selbst) <= 1 or w[-1] == selbst else 0.3
        gruende.append("mein Name")
    andere = [n for n in namen if n and n != selbst and n in w[:2]]
    if andere and selbst not in w:
        wert -= 0.45
        gruende.append("redet " + andere[0] + " an")
    if frage_vor_s is not None and frage_vor_s <= 5.0:
        wert += 0.3
        gruende.append("Antwort auf meine Frage")
    if partner and sprecher and sprecher == partner and personen > 1:
        wert += 0.2
        gruende.append("redet gerade mit mir")
    elif partner and sprecher and sprecher != partner and personen > 1 and selbst not in w:
        wert -= 0.1
    if personen > 1 and _DU & set(w):
        wert += 0.1
        gruende.append("sagt du")
    if gewoehnung and personen > 1:
        wert += gewoehnung
        gruende.append("gelernt: redet oft mit mir" if gewoehnung > 0 else "gelernt: meint meist andere")
    if naeher_db is not None and personen > 1:
        if naeher_db >= 4:
            wert += 0.1
            gruende.append("lauter als sonst, näher bei mir")
        elif naeher_db <= -6:
            wert -= 0.1
            gruende.append("leiser als sonst, weiter weg")
    if blick is True:
        wert += 0.3
        gruende.append("sieht mich an")
    elif blick is False:
        wert -= 0.2
        gruende.append("sieht weg")
    wert = round(min(1.0, max(0.0, wert)), 2)
    stufe = "an_mich" if wert >= AN_MICH else ("unklar" if wert >= UNKLAR else "nicht_an_mich")
    return {"wert": wert, "stufe": stufe, "gruende": gruende, "hinweis": None}
