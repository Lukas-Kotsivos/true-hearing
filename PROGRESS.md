# Progress

[Deutsch](PROGRESS.de.md) · Status: 2026-12-15

## Currently in progress

- Connect the word field to the test page and test bench (service works, measured).
- Melody memory: beat and metre as a separate stage.
- Speaking and listening at the same time (as in humans: recognise one's own voice, be interrupted, listen while talking).
- Integration as the hearing module of Anima's test bench.

## Log

| Date | Problem | Solution | Result | Status |
|---|---|---|---|---|
| 2026-12-15 | Text only 1 to 4 s after the end of the sentence, no word before | Continuous listening after the brain: streaming recogniser, phrases at pauses, turn end from words and intonation, re-check afterwards | 0.46 s instead of 2.3 s, 1.8 % word errors, words shown while speaking | solved |
| 2026-12-15 | Continuous listening inside the full pathway: words were cut at phrase boundaries; with 6 threads the recogniser fell 3.8 s behind while another program used two cores | One continuous recogniser per session, last word awaited, 3 threads; the slower re-check replaces the fast text once all phrases of a turn are confirmed | 6 of 6 recordings complete, end of turn reported 0.8 to 1.0 s after the speaker stops, about 1.1 CPU cores | solved |
| 2026-12-15 | Continuous listening uses about 3 CPU cores | open: fewer threads, smaller number formats | | open |
| 2026-12-15 | Left and right hemisphere worked separately | Combination after the corpus callosum: sentence type from words and intonation, spoken/sung/hummed, song from melody and words | "Du kommst morgen" with rising end becomes a question | solved |
| 2026-12-15 | Recognise a hummed song like a human | Melody memory: pitch steps + rhythm, local alignment, words from the word field combined | 8 notes: 97 % recognised, 3 % false alarms; below 6 notes only a guess | solved |
| 2026-12-15 | Speech recognition did not load (wrong audio library) | installed the matching CPU build | small version 0.25 to 0.8 s per sentence, same text as the large one | solved |
| 2026-12-15 | Is the left/right split physically necessary? | Compared a 25 ms and a 256 ms window on gaps and pitch steps | Neither window can do both; split confirmed | solved |
| 2026-12-15 | Does the right side alone carry words? | Modulation filtering after Albouy et al. 2020, speech recogniser and pitch tracker | Below 2 Hz: 0 % words, 98 % melody notes | solved |
| 2026-12-15 | Machine recogniser fails on spectrally smeared speech, humans do not | Word field receives the full signal | Split happens in the cortex model, not before the recogniser | solved |
| 2026-12-15 | Theta oscillator stuck at its limits | Frequency learns from intervals between syllable nuclei | Locks at 4.5 to 7.5 Hz; syllable count 7 % deviation | solved |
| 2026-12-15 | False "bang" at the start of speech | Startle only above -15 dBFS short-term level | No false alarms on the speech samples | solved |
