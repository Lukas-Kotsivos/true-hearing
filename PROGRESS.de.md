# Arbeitsliste

[English](PROGRESS.md) · Stand: 15.12.2026

## Gerade in Arbeit

- Wortfeld: Spracherkennungsdienst für Deutsch auf dem Prozessor.
- Einbau als Hörmodul in Animas Testfeld.

## Verlauf

| Datum | Problem | Lösung | Ergebnis | Status |
|---|---|---|---|---|
| 15.12.2026 | Ist die Teilung links/rechts physikalisch nötig? | 25-ms- und 256-ms-Fenster an Lücken und Tonschritten verglichen | Kein Fenster kann beides; Teilung bestätigt | gelöst |
| 15.12.2026 | Trägt die rechte Seite allein Wörter? | Modulationsfilter nach Albouy u. a. 2020, Spracherkennung und Tonhöhen-Verfolger | Unter 2 Hz: 0 % Wörter, 98 % Melodie-Noten | gelöst |
| 15.12.2026 | Maschinen-Erkenner scheitert an spektral verschmierter Sprache, Menschen nicht | Wortfeld bekommt das volle Signal | Teilung im Rindenmodell, nicht vor dem Erkenner | gelöst |
| 15.12.2026 | Theta-Schwinger hing an seinen Grenzen | Frequenz lernt aus Abständen der Silbenkerne | Rastet bei 4,5 bis 7,5 Hz ein; Silbenzählung 7 % Abweichung | gelöst |
| 15.12.2026 | Falscher "Knall" am Sprechbeginn | Schreck nur über -15 dBFS Kurzzeitpegel | Keine Fehlalarme an den Sprachproben | gelöst |
