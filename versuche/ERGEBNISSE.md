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
