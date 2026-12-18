# Progress

[Deutsch](PROGRESS.de.md) · Status: 2026-12-17

## Currently in progress

- Measure self-repairs with spoken sentences; who is talking to whom in real group conversations.
- Several people talking at once: assign overlapping speech, pull out one known voice.
- Anima's speech melody: one continuous generation stream per turn with text appended, instead of reshaping afterwards (reshaping sounded worse).
- Anima's own echo and coughing: check the fixes in daily use.
- Melody memory: beat and metre as a separate stage.
- Speaking and listening at the same time (as in humans: recognise one's own voice, be interrupted, listen while talking).
- Integration as the hearing module of Anima's test bench.

## Log

| Date | Problem | Solution | Result | Status |
|---|---|---|---|---|
| 2026-12-16 | Reshaping Anima's speech melody afterwards (pitch per syllable, seam between chunks) | Pitch shifting after synthesis (PSOLA, at most 3 semitones) plus a speech plan across chunks | Seam jump median 6.6 → 1.4 semitones, loudness spread 3.9 → 0.6 dB (10 chunks), but in the listening test clearly worse than the unprocessed voice (jumps, unnatural) | dropped |
| 2026-12-16 | Anima's own voice from the loudspeaker counted as someone interrupting | Echo delay found by correlating loudness curves (−1 to +3 s), damping only from frames where both sound, clock keeps running between microphone chunks; interruption only 10 dB above the expected echo; while the delay is unconfirmed, the loudest possible echo is assumed | Night test runs 1 to 4: two to three false interruptions per run at first; from run 4 on Anima is no longer cut off; a few false interruptions remained in daily use, latest fix being checked | in progress |
| 2026-12-16 | Anima's echo and short filler words were taken for other or new people | Efference copy: while Anima is speaking and nobody is louder than the expected echo, the sound counts as the own voice; a voice print is never learned from sound in which that voice is audible | Run 4: own voice recognised correctly every time | solved |
| 2026-12-16 | A cough during an answer interrupted Anima | Loud noise-like frames count as coughing; speech needs at least half voiced frames | | in progress |
| 2026-12-16 | A hoarse voice split into several unknown speakers, Anima counted three people and fell silent | An unknown voice only counts as a further person after two pieces of at least 1.5 s | | solved |
| 2026-12-16 | Misheard words were only learned slowly (from disagreement between fast and exact recogniser) | The speaker's own correction is learned at once; sound and correct text are kept for later adaptation; a fixed session speaker only learns if the voice print agrees | | solved |
| 2026-12-16 | A cough counted as interruption or end of turn | Short phrases with almost no voiced frames are reported as coughing and dropped | 0 of 43 speech phrases dropped | solved |
| 2026-12-15 | Joyful or sad: not heard from the voice | Dimensional emotion model on the CPU, once per turn | joy vs sadness AUC 0.82, vs anger 0.67 (EmoDB) | solved |
| 2026-12-15 | Who is speaking? | Voice print per phrase, known and unknown voices; tested whether an own average voice helps (as in the brain) | equal error rate 4.1 %, with own average voice 5.9 %, so not used | solved |
| 2026-12-15 | When may Anima start? Waiting for the end of the turn costs about 1 s | Start signal from several cues: intonation, lengthening, quieter voice, missing syllable, words | median 0.55 s, max 0.79 s; humans 0.2 to 0.3 s | in progress |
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
