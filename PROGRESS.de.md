# Arbeitsliste

[English](PROGRESS.md) · Stand: 15.12.2026

## Gerade in Arbeit

- Wortfeld an Testseite und Testfeld anschließen (Dienst läuft, gemessen).
- Melodie-Gedächtnis: Takt und Grundschlag als eigene Stufe.
- Einbau als Hörmodul in Animas Testfeld.

## Verlauf

| Datum | Problem | Lösung | Ergebnis | Status |
|---|---|---|---|---|
| 15.12.2026 | Linke und rechte Hälfte arbeiteten getrennt | Zusammenführung nach dem Balken: Satzart aus Wörtern und Tonfall, gesprochen/gesungen/gesummt, Lied aus Melodie und Worten | "Du kommst morgen" mit steigendem Ende wird zur Frage | gelöst |
| 15.12.2026 | Gesummtes Lied erkennen wie ein Mensch | Melodie-Gedächtnis: Tonschritte + Rhythmus, örtlicher Abgleich, Text aus dem Wortfeld fließt mit ein | 8 Töne: 97 % erkannt, 3 % Fehlalarme; unter 6 Tönen nur Vermutung | gelöst |
| 15.12.2026 | Spracherkennung lud nicht (falsche Audio-Bibliothek) | passende Prozessor-Fassung installiert | kleine Fassung 0,25 bis 0,8 s je Satz, gleicher Text wie die große | gelöst |
| 15.12.2026 | Ist die Teilung links/rechts physikalisch nötig? | 25-ms- und 256-ms-Fenster an Lücken und Tonschritten verglichen | Kein Fenster kann beides; Teilung bestätigt | gelöst |
| 15.12.2026 | Trägt die rechte Seite allein Wörter? | Modulationsfilter nach Albouy u. a. 2020, Spracherkennung und Tonhöhen-Verfolger | Unter 2 Hz: 0 % Wörter, 98 % Melodie-Noten | gelöst |
| 15.12.2026 | Maschinen-Erkenner scheitert an spektral verschmierter Sprache, Menschen nicht | Wortfeld bekommt das volle Signal | Teilung im Rindenmodell, nicht vor dem Erkenner | gelöst |
| 15.12.2026 | Theta-Schwinger hing an seinen Grenzen | Frequenz lernt aus Abständen der Silbenkerne | Rastet bei 4,5 bis 7,5 Hz ein; Silbenzählung 7 % Abweichung | gelöst |
| 15.12.2026 | Falscher "Knall" am Sprechbeginn | Schreck nur über -15 dBFS Kurzzeitpegel | Keine Fehlalarme an den Sprachproben | gelöst |
