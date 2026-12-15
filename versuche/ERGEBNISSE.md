# Measurements / Messwerte (15.12.2026, CPU)

## 1. One window cannot do both / Ein Fenster kann nicht beides (`hoerfenster.py`)

| | gap 5 ms | 10 ms | 40 ms | 80 ms | +¼ semitone | +½ | +1 | +2 |
|---|---|---|---|---|---|---|---|---|
| left (25 ms window) | 40 % | 100 % | 100 % | 100 % | 5 % | 10 % | 25 % | 45 % |
| right (256 ms window) | 0 % | 0 % | 0 % | 100 % | 100 % | 100 % | 100 % | 100 % |

## 2. Double dissociation words vs. melody / Doppeltrennung (`doppeltrennung.py`, method after Albouy et al. 2020)

8 German speech samples (synthetic voices), 6 melodies, filtered in the spectro-temporal modulation domain, resynthesised, then checked by a speech recogniser (Whisper small) and a pitch tracker.

| What remains | words understood | melody notes correct |
|---|---|---|
| everything | 100 % | 98 % |
| temporal modulation up to 8 Hz | 96 % | 98 % |
| up to 4 Hz | 55 % | 98 % |
| up to 2 Hz | 0 % | 98 % |
| up to 1 Hz | 0 % | 75 % |
| spectral modulation up to 1 cycle/octave | 96 % | 100 % |
| up to 0.5 | 18 % | 0 % |
| up to 0.25 | 0 % | 0 % |

Note: under strong spectral smearing a human still understands words (Shannon et al. 1995); the machine recogniser does not. Therefore the word field receives the full signal.

## 3. Cochlea and syllable rhythm / Schnecke und Silbentakt (`schnecke_und_takt.py`, `silben_zaehlen.py`)

- 64-channel cochlea: 38 ms compute per second of audio on one core.
- Theta oscillator locks to syllable rates of 4.5, 6 and 7.5 Hz (phase locking 1.0), 3 Hz only 0.8.
- Syllable count on 9 German samples: 7.1 % mean deviation from the syllables of the spoken text.
- Whole pathway: about 0.25 to 0.35 s compute per second of audio.

## 4. Melody memory / Melodie-Gedächtnis (`summen_erkennen.py`)

8 public-domain songs, query = random excerpt, random key, tempo 0.8 to 1.25, pitch jitter ±0.3 semitones. Hummed = synthesised and sent through the whole pathway.

| Notes heard | recognised (forms) | first place | false alarm (random melody) | recognised (hummed) | first place (hummed) |
|---|---|---|---|---|---|
| 4 | 0 % | 81 % | 0 % | | |
| 5 | 63 % | 85 % | 18 % | | |
| 6 | 68 % | 85 % | 13 % | 75 % | 97 % |
| 8 | 83 % | 95 % | 3 % | 97 % | 100 % |
| 10 | 88 % | 98 % | 1 % | | |

Consequence: a song counts as recognised from 6 notes on; before that only a guess (as in humans, who need a few notes).

## 5. Understanding while speaking / Verstehen beim Sprechen (`sofort_verstehen.py`, `live_vergleich.py`)

Recordings played in real time (20 ms pieces) on the CPU of a home PC while other programs ran. 10 recordings: 3 voices, normal, fast (x1.35), slow (x0.75), thinking pauses (2 x 0.7 s), noise at 10 dB, quiet telephone band.

| Way | text complete after speaker stops (mean / max) | words shown before the end | word errors | CPU cores busy |
|---|---|---|---|---|
| whole sentence at the end, Cohere Transcribe 2.0 (before) | 2.29 s / 4.11 s (7 recordings) | 0 % | 0 % | |
| syllable rhythm: small sentence recogniser at every syllable nucleus | 0.07 s / 0.43 s | 83 to 100 % | 4.2 % (invents words in noise) | 2.4 |
| continuous recogniser, Nemotron 3.5 ASR streaming, 0.32 s look-ahead | 0.46 s / 0.68 s | 70 to 100 % | 1.8 % | 3.1 |
| continuous recogniser, 0.56 s look-ahead | 0.68 s / 1.19 s (7 recordings) | 70 to 85 % | 1.4 % | |

Human reference: words are recognised about 200 to 300 ms after onset, often before they end; the gap between turns is about 200 ms (Gwilliams 2022, Levinson and Torreira 2015).

Full listening path (`strom_diagnose.py`, streaming recogniser inside `HoerStrom`, 6 recordings, 3 threads): text complete in all 6, end of turn reported 0.8 to 1.0 s after the speaker stopped (0.35 s pause rule + look-ahead + compute), recogniser at most 0.6 to 0.8 s behind the sound, about 1.1 CPU cores. With 6 threads while another program used two cores, the recogniser fell 3.8 s behind; therefore 3 threads.

## 6. When is it my turn? / Wann bin ich dran? (`startsignal.py`, module `true_hearing/wechsel.py`)

Humans answer about 0.1–0.3 s after the other speaker stops. They plan the answer while listening, starting about 0.5 s after the critical information (Bögels et al. 2015, Castellucci et al. 2022). Turn-final cues, mainly prosodic, trigger the start (Barthel et al. 2017). Several cues add up (Gravano & Hirschberg 2011).

Measured on 15 recordings: 3 speakers, each fast, slow, with thinking pauses, quiet telephone and noise at 10 dB. The real streaming recogniser was used and the audio was replayed in real time.

| Signal | After speech end | Fired inside the turn |
|---|---|---|
| `bereit` (prosody only: boundary tone, quieter, lengthened, expected syllable missing) | median 0.29 s | 16, at sentence boundaries inside multi-sentence turns |
| `los`, prosody only (first attempt) | 0.31 s | 10, some after a comma |
| `los`, prosody + words (current) | median 0.55 s, max 0.79 s | 9, all after complete sentences, none after a comma |
| `ende` | 0.56–0.87 s | 0 |

Prosody alone reaches human timing but cannot tell a sentence boundary inside a turn from the turn end. This matches the finding that words announce the end and prosody confirms it. The remaining ~0.3 s comes from recogniser latency; the brain avoids it by predicting the end. Next: a cohort word recogniser with lower latency, and end prediction by the planner.

Deutsch kurz: Ton allein 0,3 s, aber Fehlstarts an Satzgrenzen; mit Wortlaut 0,55 s und keine Fehlstarts mehr nach Kommas. Rest-Lücke = Verzögerung des Erkenners.


## 7. Stimmen erkennen: hilft eine innere Durchschnittsstimme? (15.12.2026)
**Frage:** Im Gehirn wird eine Stimme als Abstand zu einer gelernten Durchschnittsstimme kodiert (Latinus und Belin 2013). Wird die Erkennung besser, wenn man jeden Stimmabdruck um eine solche Norm verschiebt?

**Aufbau:**
- Daten: EmoDB, 10 Sprecher, 535 Sätze in 7 Gefühlen.
- Anlernen mit 3 neutralen Sätzen je Person. Geprüft an allen übrigen Sätzen.
- Die Norm stammt aus den jeweils anderen 5 Sprechern (zwei Hälften über Kreuz).
- Skript: `versuche/norm_stimme.py`.

| | gleiche Person (Median, 10-90 %) | andere | Gleichfehler | erkannt bei 1 % Verwechslung |
|---|---|---|---|---|
| ohne Norm | 0,58 (0,42-0,77) | 0,12 (-0,01-0,30) | 4,1 % | 90 % |
| mit Norm aus 5 Stimmen | 0,57 (0,39-0,77) | 0,09 (-0,08-0,30) | 5,9 % | 84 % |

**Befund:**
- Die eigene Norm aus wenigen Stimmen verschlechtert die Erkennung.
- Das Stimmabdruck-Modell hat seinen Stimmraum schon an über 7.000 Stimmen gelernt. Die Durchschnittsstimme steckt also schon in ihm, so wie ein Mensch seine Norm aus allen je gehörten Stimmen bildet.
- Gefühlvoll gesprochene Sätze liegen viel tiefer als ruhige: im Median 0,58 statt etwa 0,75. Darum gilt jetzt ab 0,45 eine Vermutung, ab 0,68 eine sichere Zuordnung, und die Wahrscheinlichkeit mit Vorwissen entscheidet knappe Fälle.

## 8. Tone of voice: pleasant or unpleasant? / Gefühl im Tonfall (`valenz_pruefen.py`, module `true_hearing/gefuehlston.py`, 15.12.2026)

**Question:** Can the hearing tell a joyful voice from a sad or angry one, from sound alone, without the words?

**Setup:**
- Model: audEERING wav2vec2 (dimensional emotion, trained on MSP-Podcast, CC BY-NC-SA 4.0), on the CPU, once after each turn.
- Data: EmoDB (TU Berlin), 535 German utterances by 10 actors in 7 emotions (joy n = 71, sadness n = 62, anger n = 127). Acted speech, so emotions are clearer than in everyday talk.
- Measure: probability that a joyful utterance receives a higher valence value than an utterance of the other emotion (AUC, 0.5 = chance, 1 = always right).

| Pair | AUC |
|---|---|
| joy vs sadness | 0.82 |
| joy vs anger | 0.67 |

Compute time: about 0.3 s per utterance on the CPU (median).

**Reading:** Joy and sadness are separated well. Joy and anger are harder, because both are loud and aroused; humans also need the words here (Banse and Scherer 1996). The value is used as a hint, not as a judgement. Not yet measured on spontaneous speech.

Deutsch kurz: Freude gegen Trauer 0,82, gegen Ärger 0,67 (EmoDB, gespielte Gefühle), etwa 0,3 s auf dem Prozessor. Nur ein Hinweis, kein Urteil.

## 9. Coughing and throat clearing are not speech / Husten ist keine Sprache (module `true_hearing/strom.py`, 16.12.2026)

**Problem:** In a live test with a hoarse, coughing speaker, a cough counted as an interruption or as the end of a turn.

**Rule:** A phrase of 0.2 to 1 s in which less than a quarter of the loud frames are voiced (flat spectrum, no harmonics) is reported as `husten` and dropped: no words, no turn end, no interruption, no voice print. "He keeps talking" is only reported once voiced sound follows.

**Check:** 43 speech phrases from the recordings used above were sent through the rule before it went live: 0 were dropped as coughing. A first version without the 0.2 s minimum dropped 2 unvoiced bursts of 0.13 s inside speech; the minimum was set after that. Not yet measured: how many real coughs are caught (needs recordings of real coughing).

## 10. Built, measurement pending / Gebaut, Messung offen

- Self-repair ("am Montag, äh, Dienstag"): disfluency detector from sound and words, literal and cleaned text, no start signal while a repair is open (`reparatur.py`, unit tests). A measurement with spoken sentences containing slips is being prepared.
- Who is talking to whom (`adressat.py`), own voice by efference copy (the speaking side sends what it plays), adaptation to a speaker (`anpassung.py`): unit tests and first scripted conversations with Anima's test bed; not yet measured in real group conversations.
