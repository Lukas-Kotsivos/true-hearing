# Arbeitsliste

[English](PROGRESS.md) · Stand: 17.12.2026

## Gerade in Arbeit

- Selbstkorrekturen mit gesprochenen Sätzen messen; wer mit wem redet, in echten Gruppengesprächen.
- Mehrere reden gleichzeitig: Überlappung zuordnen, eine bekannte Stimme gezielt herausziehen.
- Animas Sprechmelodie: ein durchgehender Erzeugungsstrom je Redebeitrag, Text wird angehängt, statt nachträglich zu formen (klang schlechter).
- Animas eigenes Echo und Husten: Korrekturen im Alltag prüfen.
- Melodie-Gedächtnis: Takt und Grundschlag als eigene Stufe.
- Sprechen und Hören gleichzeitig (wie beim Menschen: eigene Stimme erkennen, unterbrochen werden, zuhören beim Reden).
- Einbau als Hörmodul in Animas Testfeld.

## Verlauf

| Datum | Problem | Lösung | Ergebnis | Status |
|---|---|---|---|---|
| 16.12.2026 | Animas Sprechmelodie nachträglich formen (Tonhöhe je Silbe, Naht zwischen Stücken) | Tonhöhe nach dem Erzeugen verschieben (PSOLA, höchstens 3 Halbtöne), dazu ein Sprechplan über Stücke | Nahtsprung Median 6,6 → 1,4 Halbtöne, Lautstärke-Streuung 3,9 → 0,6 dB (10 Stücke), im Hörtest aber deutlich schlechter als die unbearbeitete Stimme (Sprünge, unnatürlich) | verworfen |
| 16.12.2026 | Animas eigene Stimme aus dem Lautsprecher zählte als Dazwischenreden | Echo-Verzögerung über Korrelation der Lautstärkeverläufe (−1 bis +3 s), Dämpfung nur aus Rahmen, in denen beide klingen, Uhr läuft zwischen Mikrofon-Stücken weiter; Dazwischenreden erst 10 dB über dem erwarteten Echo; solange die Verzögerung unbestätigt ist, gilt das lauteste mögliche Echo | Nächtliche Proben 1 bis 4: anfangs zwei bis drei falsche Unterbrechungen je Probe; ab Probe 4 wird Anima nicht mehr abgeschnitten; im Alltag noch vereinzelt, letzte Korrektur wird geprüft | in Arbeit |
| 16.12.2026 | Animas Echo und kurze Füllwörter galten als andere oder neue Personen | Efferenzkopie: solange Anima spricht und niemand lauter ist als das erwartete Echo, gilt der Ton als eigene Stimme; ein Stimmabdruck wird nie aus Gehörtem gelernt, in dem diese Stimme mitklingt | Probe 4: eigene Stimme jedes Mal richtig erkannt | gelöst |
| 16.12.2026 | Husten während einer Antwort unterbrach Anima | Laute rauschartige Rahmen zählen als Husten; Sprache braucht mindestens die Hälfte stimmhafte Rahmen | | in Arbeit |
| 16.12.2026 | Eine heisere Stimme zerfiel in mehrere Unbekannte, Anima zählte drei Personen und schwieg | Eine unbekannte Stimme zählt erst ab zwei Stücken von mindestens 1,5 s als weitere Person | | gelöst |
| 16.12.2026 | Falsch verstandene Wörter wurden nur langsam gelernt (aus Uneinigkeit von schnellem und genauem Erkenner) | Die eigene Berichtigung der sprechenden Person wird sofort gelernt; Ton und richtiger Text werden für spätere Anpassung aufgehoben; eine feste Sitzungsperson lernt nur, wenn der Stimmabdruck sie auch erkennt | | gelöst |
| 16.12.2026 | Husten zählte als Dazwischenreden oder Redeende | Kurze Phrasen fast ohne stimmhafte Rahmen werden als Husten gemeldet und verworfen | 0 von 43 Sprachphrasen verworfen | gelöst |
| 15.12.2026 | Froh oder traurig: aus der Stimme nicht gehört | Gefühlsmodell (Dimensionen) auf dem Prozessor, einmal je Redebeitrag | Freude gegen Trauer AUC 0,82, gegen Ärger 0,67 (EmoDB) | gelöst |
| 15.12.2026 | Wer spricht? | Stimmabdruck je Phrase, bekannte und unbekannte Stimmen; geprüft, ob eine eigene Durchschnittsstimme hilft (wie im Gehirn) | Gleichfehlerrate 4,1 %, mit eigener Durchschnittsstimme 5,9 %, daher nicht genutzt | gelöst |
| 15.12.2026 | Wann darf Anima anfangen? Warten aufs Redeende kostet etwa 1 s | Startsignal aus mehreren Hinweisen: Tonfall, Dehnung, leiser werden, ausbleibende Silbe, Wortlaut | Median 0,55 s, höchstens 0,79 s; Mensch 0,2 bis 0,3 s | in Arbeit |
| 15.12.2026 | Text erst 1 bis 4 s nach dem Satzende, kein Wort vorher | Fortlaufendes Hören nach Gehirn-Vorbild: fortlaufender Erkenner, Phrasen an Pausen, Ende aus Wortlaut und Tonfall, Nachprüfung danach | 0,46 s statt 2,3 s, 1,8 % Wortfehler, Wörter schon beim Sprechen | gelöst |
| 15.12.2026 | Fortlaufendes Hören im ganzen Hörweg: Wörter wurden an Phrasengrenzen zerschnitten; mit 6 Fäden fiel der Erkenner 3,8 s zurück, während ein anderes Programm zwei Kerne belegte | Ein durchgehender Erkenner je Sitzung, letztes Wort wird abgewartet, 3 Fäden; die langsamere Nachprüfung ersetzt den schnellen Text, sobald alle Phrasen eines Redebeitrags bestätigt sind | 6 von 6 Aufnahmen vollständig, Ende des Redebeitrags 0,8 bis 1,0 s nach dem Sprechende gemeldet, etwa 1,1 Rechenkerne | gelöst |
| 15.12.2026 | Fortlaufendes Hören belegt etwa 3 Rechenkerne | noch offen: weniger Fäden, kleinere Zahlenformate | | offen |
| 15.12.2026 | Linke und rechte Hälfte arbeiteten getrennt | Zusammenführung nach dem Balken: Satzart aus Wörtern und Tonfall, gesprochen/gesungen/gesummt, Lied aus Melodie und Worten | "Du kommst morgen" mit steigendem Ende wird zur Frage | gelöst |
| 15.12.2026 | Gesummtes Lied erkennen wie ein Mensch | Melodie-Gedächtnis: Tonschritte + Rhythmus, örtlicher Abgleich, Text aus dem Wortfeld fließt mit ein | 8 Töne: 97 % erkannt, 3 % Fehlalarme; unter 6 Tönen nur Vermutung | gelöst |
| 15.12.2026 | Spracherkennung lud nicht (falsche Audio-Bibliothek) | passende Prozessor-Fassung installiert | kleine Fassung 0,25 bis 0,8 s je Satz, gleicher Text wie die große | gelöst |
| 15.12.2026 | Ist die Teilung links/rechts physikalisch nötig? | 25-ms- und 256-ms-Fenster an Lücken und Tonschritten verglichen | Kein Fenster kann beides; Teilung bestätigt | gelöst |
| 15.12.2026 | Trägt die rechte Seite allein Wörter? | Modulationsfilter nach Albouy u. a. 2020, Spracherkennung und Tonhöhen-Verfolger | Unter 2 Hz: 0 % Wörter, 98 % Melodie-Noten | gelöst |
| 15.12.2026 | Maschinen-Erkenner scheitert an spektral verschmierter Sprache, Menschen nicht | Wortfeld bekommt das volle Signal | Teilung im Rindenmodell, nicht vor dem Erkenner | gelöst |
| 15.12.2026 | Theta-Schwinger hing an seinen Grenzen | Frequenz lernt aus Abständen der Silbenkerne | Rastet bei 4,5 bis 7,5 Hz ein; Silbenzählung 7 % Abweichung | gelöst |
| 15.12.2026 | Falscher "Knall" am Sprechbeginn | Schreck nur über -15 dBFS Kurzzeitpegel | Keine Fehlalarme an den Sprachproben | gelöst |
