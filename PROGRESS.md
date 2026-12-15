# Progress

[Deutsch](PROGRESS.de.md) · Status: 2026-12-15

## Currently in progress

- Word field: CPU speech recognition service for German.
- Integration as the hearing module of Anima's test bench.

## Log

| Date | Problem | Solution | Result | Status |
|---|---|---|---|---|
| 2026-12-15 | Is the left/right split physically necessary? | Compared a 25 ms and a 256 ms window on gaps and pitch steps | Neither window can do both; split confirmed | solved |
| 2026-12-15 | Does the right side alone carry words? | Modulation filtering after Albouy et al. 2020, speech recogniser and pitch tracker | Below 2 Hz: 0 % words, 98 % melody notes | solved |
| 2026-12-15 | Machine recogniser fails on spectrally smeared speech, humans do not | Word field receives the full signal | Split happens in the cortex model, not before the recogniser | solved |
| 2026-12-15 | Theta oscillator stuck at its limits | Frequency learns from intervals between syllable nuclei | Locks at 4.5 to 7.5 Hz; syllable count 7 % deviation | solved |
| 2026-12-15 | False "bang" at the start of speech | Startle only above -15 dBFS short-term level | No false alarms on the speech samples | solved |
