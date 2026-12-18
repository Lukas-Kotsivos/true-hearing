# True Hearing

[Deutsch](README.de.md) · [Progress](PROGRESS.md)

A model of the human hearing pathway for AI systems, built station by station after the brain: ear, cochlea, auditory nerve, brainstem, thalamus, and a left and a right auditory cortex. It runs on a normal CPU with numpy only.

True Hearing is a sister project of [Anima](https://github.com/Lukas-Kotsivos/anima), where it serves as the hearing module. The goal is to reproduce the *function* of each station, not its biological structure.

Like Anima, it is run by an independent researcher and privately funded. There is no company or institution behind it.

## Why two hemispheres

A single analysis window cannot be precise in time and in pitch at the same time. The brain solves this by splitting the work (Zatorre et al. 2002, Poeppel 2003, Albouy et al. 2020):

- **Left auditory cortex, "what":** short windows (about 25 ms). It locks onto the syllable rhythm (theta, 4 to 8 Hz) and samples each syllable in fine time slices (gamma, about 40 Hz). Speech sounds differ by 20 to 40 ms (for example the voice onset that separates "b" from "p"), so this timing is what makes words recognisable.
- **Right auditory cortex, "how":** long windows (150 to 300 ms). Fine pitch, melody, sentence intonation (a rising end sounds like a question), timbre, arousal. No language model and no word meaning on this side.

Both sides receive the same input. The split is a processing preference, not a hard cut.

## Stations

| Station | Function | Implementation | Closeness |
|---|---|---|---|
| Outer and middle ear | boost around 3 kHz, attenuate very loud sound | frequency response, delayed level reflex | function |
| Cochlea | split sound by pitch, amplify quiet sounds | 64 gammatone channels on the ERB scale, inner hair cells (rectify, compress, 1 kHz low-pass), slow gain control | close |
| Auditory nerve | fibres with different thresholds | three fibre types per channel | close |
| Cochlear nucleus | onsets and short gaps | onset detector per channel, gap detector on high channels | close |
| Superior olive | direction from two ears | phase cross-correlation of two microphones (needs 2+ microphones) | function |
| Inferior colliculus | modulation filters, pitch from timing, startle | modulation bands 2 to 64 Hz, summary autocorrelation (Meddis and O'Mard), startle detector | close |
| Thalamus | gate, habituation, fast route to the amygdala | attention gate, habituation to repeated sounds, callback for bangs | function |
| Left cortex | syllables, tempo, rhythm, pauses | syllable nuclei and adaptive theta oscillator, fine time-frequency image | close |
| Word field | words | an external speech recognition service (OpenAI-compatible endpoint); the one replacement part | replacement |
| Right cortex | pitch, intonation, melody, timbre | long-window pitch, intonation contour, notes and intervals, timbre vector | close |
| Both hemispheres together | meaning from what and how | words (left) and intonation or melody (right) combined after the corpus callosum: a question without question word is recognised by the rising end, spoken, sung or hummed is told apart by held notes, a song is recognised from melody and sung words | function |
| Continuous listening | understand while someone speaks | `strom.py`: a streaming recogniser (Nemotron 3.5 ASR streaming, German) hears every sound once and passes words on as they appear; phrases close at pauses, the end of a turn is predicted from words (left) and the final pitch movement (right); a slower recogniser re-checks each phrase afterwards; "he keeps talking" is reported if speech resumes | function |
| Melody memory | recognise a hummed or sung song after a few notes | songs stored as pitch steps and duration ratios (independent of key and tempo), local alignment, expectation of the next steps; sung words from the word field are combined | function |
| Corpus callosum | exchange of finished results | `balken` values from -1 to 1 (question tone, liveliness, tempo, arousal, startle; slow: loudness, attention) | function |

Words are the one part that cannot be rebuilt one to one: humans learn sounds and words over years. A ready-made speech recognition model takes this place and receives the full signal.

## Measurements

See [versuche/ERGEBNISSE.md](versuche/ERGEBNISSE.md) for all numbers and the scripts that produced them. In short:

<p align="center"><img src="bilder/text-after-speech-end.png" alt="Time until the full text is available after the speaker stops" width="100%"></p>

*Figure 1.* Each dot is one recording, the black bar is the mean. Recordings were played in real time in 20 ms pieces on the CPU of a home PC while other programs ran: 3 voices (synthetic) speaking the same German sentences, plus variants (fast x1.35, slow x0.75, two thinking pauses of 0.7 s, noise at 10 dB, quiet telephone band). The earlier way was measured on 7 of the 10 recordings. Word errors: 0 % (before), 1.8 % (continuous), 4.2 % (syllable-rhythm variant, which invents words in noise and is therefore not used). Scripts: `versuche/live_vergleich.py`, `versuche/sofort_verstehen.py`.

<p align="center"><img src="bilder/melody-memory.png" alt="Song recognition by number of notes heard" width="100%"></p>

*Figure 2.* Melody memory with 8 public-domain songs. Each point: share of trials, with a 95 % confidence interval (Wilson). Note sequences: n = 120 queries per point, as pitch steps and durations. Hummed: n = 32 queries per point, synthesised and sent through the whole hearing pathway. False alarms: random melodies of the same length that are reported as a known song. The rule "below 6 notes only a guess" was set after this test, based on the false alarms at 5 notes. Script: `versuche/summen_erkennen.py`.

- A 25 ms window detects 10 ms gaps (100 %) but only 25 % of one-semitone steps; a 256 ms window detects quarter tones (100 %) but no gap below 80 ms.
- Smearing the temporal modulation below 2 Hz leaves 0 % of the words for a speech recogniser while 98 % of melody notes stay correct.
- The theta oscillator locks to syllable rates of 4.5 to 7.5 Hz. Syllable counting on 9 German samples: 7 % mean deviation.
- Melody memory, 8 public-domain songs, hummed through the whole pathway with random key, tempo and slight off-pitch: after 6 notes 75 % recognised (97 % first place), after 8 notes 97 % (100 %). False alarms on random melodies: 13 % at 6 notes, 3 % at 8 notes; below 6 notes only a guess is given.
- Continuous listening in real time on the CPU (10 recordings: normal, fast, slow, thinking pauses, noise at 10 dB, quiet telephone sound): text complete 0.46 s after the speaker stops (max 0.68 s), 70 to 100 % of the words already shown while still speaking, 1.8 % word errors. Before (whole sentence at the end, large recogniser): 2.3 s on average, up to 4.1 s, no word before the end.
- Word field (Cohere Transcribe 2.0 on CPU): small version 0.25 to 0.8 s, large version 1.1 to 3.8 s for 4 to 7 s of German speech, same text in both.
- About 0.25 to 0.35 s of CPU time per second of audio for the whole pathway (one core).

**Conversation, first results (15 and 16 December 2026).** Measured so far only with recordings (synthetic voices) and a speech database, not yet in real conversation. Details and scripts in [versuche/ERGEBNISSE.md](versuche/ERGEBNISSE.md), sections 6 to 10.

| What | Result | Data |
|---|---|---|
| Start signal "my turn" from intonation and words | median 0.55 s after the speaker stops, max 0.79 s; no false start after a comma, 9 after complete sentences inside a turn | 15 recordings, 3 voices, fast, slow, thinking pauses, telephone, noise |
| Start signal from intonation only | median 0.29 s, but cannot tell a sentence boundary from the end of the turn | same |
| Who is speaking (voice print) | equal error rate 4.1 %; an own "average voice" as reference made it worse (5.9 %) | EmoDB, 10 speakers, 535 utterances |
| Joyful or sad / angry voice | AUC 0.82 (joy vs sadness), 0.67 (joy vs anger), 0.3 s on the CPU | EmoDB, acted |
| Coughing is not speech | 0 of 43 speech phrases dropped as coughing | recordings above |

In progress, not yet measured: self-repairs ("Monday, uh, Tuesday"), who is talking to whom, own voice by efference copy, listening while Anima speaks. Humans need about 0.2 to 0.3 s for the start; the remaining gap comes from the delay of the word recogniser.

## Use

```bash
python3 -m unittest discover -s tests -v      # checks with synthetic sounds
python3 -m true_hearing.dienst                # test page at http://127.0.0.1:8794
```

```python
from true_hearing import Hoerweg
ergebnis = Hoerweg()(audio_16khz_mono_float32)
ergebnis["links"]["silben"], ergebnis["rechts"]["satzmelodie"], ergebnis["balken"]
```

On the test page, "Live hören" shows words while you speak and when the end of your turn was detected.

On the test page, a recording with at least four notes can be stored as a new song ("remember as song"); own songs are kept in `daten/lieder.json`.

A speech recognition service for the word field can be set with `TRUE_HEARING_WORTFELD_URL`. Identifiers in the code are German.

## Sources

- Albouy, Benjamin, Morillon, Zatorre (2020). Distinct sensitivity to spectrotemporal modulation supports brain asymmetry for speech and melody. Science 367.
- Poeppel (2003). The analysis of speech in different temporal integration windows. Speech Communication 41.
- Giraud, Poeppel (2012). Cortical oscillations and speech processing. Nature Neuroscience 15.
- Zatorre, Belin, Penhune (2002). Structure and function of auditory cortex: music and speech. Trends in Cognitive Sciences 6.
- Friederici, von Cramon, Kotz (2007). Role of the corpus callosum in speech comprehension. Neuron 53.
- Rauschecker, Scott (2009). Maps and streams in the auditory cortex. Nature Neuroscience 12.
- Shannon et al. (1995). Speech recognition with primarily temporal cues. Science 270.
- Patterson et al. (1992), gammatone filters; Glasberg, Moore (1990), ERB scale; Meddis, O'Mard (1997), summary autocorrelation.
- Lyon et al. (2024). The CARFAC v2 cochlear model. arXiv:2404.17490.

## License and use

True Hearing is a sister project of [Anima](https://github.com/Lukas-Kotsivos/anima). It may be used freely by private individuals and for research, but not to make money.

- Allowed: using, studying and changing the code, building on it and contributing, for private, educational and research purposes, including at universities, public research institutions and non-profit organisations.
- Not allowed: commercial use, such as selling, paid services or use in a company's products.
- Code: [PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/), full text in [LICENSE](LICENSE). Documentation and measurement results: [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
- Reason: the work is meant to benefit people and research and should not be exploited for profit.
- Because commercial use is excluded, this is not open source in the strict sense of the Open Source Initiative, but a freely available, noncommercial project. A license sets the legal rules; it cannot technically prevent misuse.
- Third-party models and libraries keep their own licenses and are not part of this repository.
- Commercial use is only possible with written permission from the rights holder. Contributions are accepted under the licenses above; by contributing, you also allow the rights holder to use your contribution under other terms.
