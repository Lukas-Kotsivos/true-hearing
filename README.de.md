# True Hearing

[English](README.md) · [Arbeitsliste](PROGRESS.de.md)

Ein Modell des menschlichen Hörwegs für KI-Systeme, Station für Station nach dem Gehirn gebaut: Ohr, Schnecke, Hörnerv, Hirnstamm, Thalamus sowie linke und rechte Hörrinde. Läuft auf einem normalen Prozessor, nur mit numpy.

True Hearing ist ein Schwesterprojekt von [Anima](https://github.com/Lukas-Kotsivos/anima) und dient dort als Hörmodul. Ziel ist, die *Funktion* jeder Station nachzubilden, nicht ihren biologischen Aufbau.

Wie Anima wird es von einem unabhängigen Forscher betrieben und privat finanziert. Dahinter stehen kein Unternehmen und keine Einrichtung.

## Warum zwei Hälften

Ein einzelnes Analysefenster kann nicht zugleich zeitlich und in der Tonhöhe genau sein. Das Gehirn teilt die Arbeit deshalb auf (Zatorre u. a. 2002, Poeppel 2003, Albouy u. a. 2020):

- **Linke Hörrinde, "was":** kurze Fenster (etwa 25 ms). Sie rastet auf den Silbentakt ein (Theta, 4 bis 8 Hz) und tastet jede Silbe in feinen Zeitscheiben ab (Gamma, etwa 40 Hz). Sprachlaute unterscheiden sich um 20 bis 40 ms (etwa der Stimmeinsatz, der "b" von "p" trennt), darum macht dieser Takt Wörter erkennbar.
- **Rechte Hörrinde, "wie":** lange Fenster (150 bis 300 ms). Feine Tonhöhe, Melodie, Satzmelodie (ein steigendes Ende klingt wie eine Frage), Klangfarbe, Erregung. Auf dieser Seite gibt es kein Sprachmodell und keinen Wortsinn.

Beide Seiten bekommen dasselbe Signal. Die Aufteilung ist eine Vorliebe in der Verarbeitung, keine harte Trennung.

## Stationen

| Station | Funktion | Umsetzung | Nähe |
|---|---|---|---|
| Außen- und Mittelohr | hebt um 3 kHz an, dämpft sehr Lautes | Frequenzgang, verzögerter Pegelreflex | Funktion |
| Schnecke | zerlegt nach Tonhöhe, verstärkt Leises | 64 Gammaton-Kanäle auf der ERB-Skala, innere Haarzellen (gleichrichten, stauchen, Tiefpass 1 kHz), langsame Regelung | nah |
| Hörnerv | Fasern mit verschiedenen Schwellen | drei Fasertypen je Kanal | nah |
| Schneckenkern | Einsätze und kurze Lücken | Einsatz-Melder je Kanal, Lücken-Melder auf hohen Kanälen | nah |
| Obere Olive | Richtung aus zwei Ohren | Phasen-Kreuzkorrelation zweier Mikrofone (braucht 2+ Mikrofone) | Funktion |
| Unterer Hügel | Modulationsfilter, Tonhöhe aus dem Zeitmuster, Schreck | Modulationsbänder 2 bis 64 Hz, Summen-Autokorrelation (Meddis und O'Mard), Schreck-Melder | nah |
| Thalamus | Tor, Gewöhnung, schneller Weg zum Mandelkern | Aufmerksamkeits-Tor, Gewöhnung an wiederkehrende Geräusche, Rückruf bei Knall | Funktion |
| Linke Rinde | Silben, Tempo, Rhythmus, Pausen | Silbenkerne und lernender Theta-Schwinger, feines Zeit-Ton-Bild | nah |
| Wortfeld | Wörter | externer Spracherkennungsdienst (OpenAI-kompatibel); das eine Ersatzteil | Ersatz |
| Rechte Rinde | Tonhöhe, Satzmelodie, Melodie, Klangfarbe | Tonhöhe über lange Fenster, Satzmelodie, Noten und Intervalle, Klangfarben-Vektor | nah |
| Beide Hälften zusammen | Sinn aus WAS und WIE | Wörter (links) und Tonfall oder Melodie (rechts) nach dem Balken zusammengeführt: eine Frage ohne Fragewort wird am steigenden Ende erkannt, gesprochen, gesungen oder gesummt an gehaltenen Tönen unterschieden, ein Lied aus Melodie und gesungenen Wörtern erkannt | Funktion |
| Fortlaufendes Hören | verstehen, während jemand spricht | `strom.py`: ein fortlaufender Erkenner (Nemotron 3.5 ASR Streaming, Deutsch) hört jeden Laut einmal mit und gibt Wörter weiter, sobald sie da sind; Phrasen schließen an Pausen, das Ende eines Redebeitrags wird aus Wortlaut (links) und Tonhöhenverlauf am Schluss (rechts) vorhergesagt; eine langsamere Erkennung prüft jede Phrase danach; redet er doch weiter, kommt eine Meldung | Funktion |
| Melodie-Gedächtnis | erkennt ein gesummtes oder gesungenes Lied nach wenigen Tönen | Lieder als Tonschritte und Längenverhältnisse gespeichert (unabhängig von Tonart und Tempo), örtlicher Abgleich, Erwartung der nächsten Schritte; gesungene Wörter aus dem Wortfeld fließen mit ein | Funktion |
| Balken | Austausch fertiger Ergebnisse | `balken`-Werte von -1 bis 1 (Frage-Ton, Lebhaftigkeit, Tempo, Erregung, Schreck; langsam: Lautstärke, Aufmerksamkeit) | Funktion |

Nur die Wörter lassen sich nicht 1:1 nachbauen: Menschen lernen Laute und Wörter über Jahre. Ein fertiges Spracherkennungsmodell übernimmt diese Stelle und bekommt das volle Signal.

## Messwerte

Alle Zahlen und die Skripte, die sie erzeugt haben, stehen in [versuche/ERGEBNISSE.md](versuche/ERGEBNISSE.md). Kurz:

<p align="center"><img src="bilder/text-after-speech-end.de.png" alt="Zeit, bis der ganze Text nach dem Sprechende da ist" width="100%"></p>

*Abbildung 1.* Jeder Punkt ist eine Aufnahme, der schwarze Strich der Mittelwert. Die Aufnahmen liefen in Echtzeit in 20-ms-Stücken auf dem Prozessor eines Heim-PCs, während andere Programme liefen: 3 Stimmen (künstlich erzeugt) mit denselben deutschen Sätzen, dazu Varianten (schnell x1,35, langsam x0,75, zwei Denkpausen von 0,7 s, Rauschen 10 dB, leiser Telefonklang). Der bisherige Weg wurde an 7 der 10 Aufnahmen gemessen. Wortfehler: 0 % (bisher), 1,8 % (fortlaufend), 4,2 % (Variante Silbentakt, die bei Rauschen Wörter erfindet und deshalb nicht genutzt wird). Skripte: `versuche/live_vergleich.py`, `versuche/sofort_verstehen.py`.

<p align="center"><img src="bilder/melody-memory.de.png" alt="Lied-Erkennung nach Anzahl gehörter Töne" width="100%"></p>

*Abbildung 2.* Melodie-Gedächtnis mit 8 gemeinfreien Liedern. Jeder Punkt: Anteil der Versuche mit 95-%-Vertrauensbereich (Wilson). Tonfolgen: n = 120 Anfragen je Punkt, als Tonschritte und Dauern. Gesummt: n = 32 Anfragen je Punkt, künstlich erzeugt und durch den ganzen Hörweg geschickt. Fehlalarm: gleich lange Zufallsmelodien, die als bekanntes Lied gemeldet werden. Die Regel „unter 6 Tönen nur eine Vermutung“ wurde nach diesem Test festgelegt, wegen der Fehlalarme bei 5 Tönen. Skript: `versuche/summen_erkennen.py`.

- Ein 25-ms-Fenster erkennt 10-ms-Lücken (100 %), aber nur 25 % der Halbtonschritte; ein 256-ms-Fenster erkennt Vierteltöne (100 %), aber keine Lücke unter 80 ms.
- Wird der Zeitverlauf unter 2 Hz verschmiert, versteht eine Spracherkennung 0 % der Wörter, während 98 % der Melodie-Noten richtig bleiben.
- Der Theta-Schwinger rastet auf Silbentakte von 4,5 bis 7,5 Hz ein. Silbenzählung an 9 deutschen Proben: 7 % mittlere Abweichung.
- Melodie-Gedächtnis, 8 gemeinfreie Lieder, durch den ganzen Hörweg gesummt mit zufälliger Tonart, Tempo und leicht schiefen Tönen: nach 6 Tönen 75 % erkannt (97 % auf Platz 1), nach 8 Tönen 97 % (100 %). Fehlalarme bei Zufallsmelodien: 13 % bei 6 Tönen, 3 % bei 8 Tönen; unter 6 Tönen gibt es nur eine Vermutung.
- Fortlaufendes Hören in Echtzeit auf dem Prozessor (10 Aufnahmen: normal, schnell, langsam, Denkpausen, Rauschen 10 dB, leise mit Telefonklang): Text 0,46 s nach dem Sprechende vollständig (höchstens 0,68 s), 70 bis 100 % der Wörter stehen schon während des Sprechens da, 1,8 % Wortfehler. Vorher (ganzer Satz am Ende, große Erkennung): im Mittel 2,3 s, bis 4,1 s, vorher kein Wort.
- Wortfeld (Cohere Transcribe 2.0 auf dem Prozessor): kleine Fassung 0,25 bis 0,8 s, große Fassung 1,1 bis 3,8 s für 4 bis 7 s deutsche Sprache, bei beiden derselbe Text.
- Etwa 0,25 bis 0,35 s Rechenzeit je Sekunde Ton für den ganzen Hörweg (ein Kern).

**Gespräch, erste Ergebnisse (15. und 16. Dezember 2026).** Bisher nur mit Aufnahmen (künstlich erzeugte Stimmen) und einer Sprachdatenbank gemessen, noch nicht im echten Gespräch. Einzelheiten und Skripte in [versuche/ERGEBNISSE.md](versuche/ERGEBNISSE.md), Abschnitte 6 bis 10.

| Was | Ergebnis | Daten |
|---|---|---|
| Startsignal "ich bin dran" aus Tonfall und Wortlaut | Median 0,55 s nach dem Sprechende, höchstens 0,79 s; kein Fehlstart nach Komma, 9 nach ganzen Sätzen mitten im Redebeitrag | 15 Aufnahmen, 3 Stimmen, schnell, langsam, Denkpausen, Telefon, Rauschen |
| Startsignal nur aus dem Tonfall | Median 0,29 s, trennt aber Satzgrenze und Redeende nicht | dieselben |
| Wer spricht (Stimmabdruck) | Gleichfehlerrate 4,1 %; eine eigene "Durchschnittsstimme" als Bezug machte es schlechter (5,9 %) | EmoDB, 10 Sprecher, 535 Sätze |
| Frohe oder traurige / ärgerliche Stimme | AUC 0,82 (Freude gegen Trauer), 0,67 (Freude gegen Ärger), 0,3 s auf dem Prozessor | EmoDB, gespielt |
| Husten ist keine Sprache | 0 von 43 Sprachphrasen als Husten verworfen | Aufnahmen wie oben |

In Arbeit, noch nicht gemessen: Selbstkorrekturen ("Montag, äh, Dienstag"), wer mit wem redet, eigene Stimme per Efferenzkopie, Zuhören während Anima spricht. Der Mensch braucht für den Start etwa 0,2 bis 0,3 s; die Rest-Lücke kommt von der Verzögerung der Worterkennung.

## Nutzung

```bash
python3 -m unittest discover -s tests -v      # Prüfungen mit künstlichen Tönen
python3 -m true_hearing.dienst                # Testseite unter http://127.0.0.1:8794
```

Auf der Testseite zeigt "Live hören" die Wörter schon beim Sprechen und wann das Ende des Redebeitrags erkannt wurde.

Auf der Testseite lässt sich eine Aufnahme mit mindestens vier Tönen als neues Lied merken; eigene Lieder liegen in `daten/lieder.json`.

Ein Spracherkennungsdienst für das Wortfeld wird über `TRUE_HEARING_WORTFELD_URL` angegeben.

## Quellen

Siehe [englische Fassung](README.md#sources).

## Lizenz und Nutzung

True Hearing ist ein Schwesterprojekt von [Anima](https://github.com/Lukas-Kotsivos/anima). Es darf von Privatpersonen und für die Forschung frei genutzt werden, aber nicht, um damit Geld zu verdienen.

- Erlaubt: Code nutzen, untersuchen und verändern, darauf aufbauen und mitbauen, für private Zwecke, Bildung und Forschung, auch an Hochschulen, öffentlichen Forschungseinrichtungen und in gemeinnützigen Organisationen.
- Nicht erlaubt: kommerzielle Nutzung, etwa Verkauf, bezahlte Dienste oder Einsatz in Produkten von Unternehmen.
- Code: [PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/), voller Text in [LICENSE](LICENSE). Dokumentation und Messergebnisse: [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
- Begründung: Die Arbeit soll Menschen und der Forschung nützen und nicht zum Geldverdienen ausgenutzt werden.
- Weil kommerzielle Nutzung ausgeschlossen ist, ist das kein Open Source im strengen Sinn der Open Source Initiative, sondern ein frei zugängliches, nichtkommerzielles Projekt. Eine Lizenz legt die rechtlichen Regeln fest; Missbrauch technisch verhindern kann sie nicht.
- Fremde Modelle und Bibliotheken behalten ihre eigenen Lizenzen und sind nicht Teil dieses Repositorys.
- Kommerzielle Nutzung nur mit schriftlicher Erlaubnis des Rechteinhabers. Beiträge werden unter den obigen Lizenzen angenommen; wer beiträgt, erlaubt dem Rechteinhaber zusätzlich, den Beitrag auch zu anderen Bedingungen zu nutzen.
