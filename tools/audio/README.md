# tools/audio: procedural game audio

Every sound in `assets/audio/*.ogg` is synthesised from scratch by the pure-Python
(stdlib only, no numpy) scripts in this folder, then encoded with ffmpeg
(`libvorbis -q:a 5`). Don't hand-edit the `.ogg` files. Change a recipe and rebuild.

```sh
python3 tools/audio/build_audio.py                      # everything (~45 s on 8 cores)
python3 tools/audio/build_audio.py --only bonk,ui_coin  # just some
python3 tools/audio/build_audio.py --list               # names + class
python3 tools/audio/build_audio.py --keep-wav           # also keep WAVs in tools/audio/_wav/
python3 tools/audio/analyze.py [name ...]               # QA of the encoded .ogg files
```

Requirements: Python 3.8+ and `ffmpeg` (with libvorbis) on PATH. Output is 44.1 kHz.
The build prints a QA table (duration, peak, RMS, DC, loop seam).

## Files

| file | what |
|------|------|
| `synth.py` | DSP library: oscillators (sine, band-limited additive saw/square/tri/pulse, wavetable, 2-op FM), envelopes (ADSR, exp decay, piecewise lin/exp), noise, filters (one-pole, RBJ biquad, TPT state-variable with per-sample cutoff sweeps), block-processed feedback delay / echo, Freeverb-style stereo reverb (run at SR/2), loop tools (`fold`, `loop_xfade`), look-ahead limiter, normalisation, WAV writer, stats |
| `instruments.py` | note-level voices: FM e-piano, wavetable pad, round bass, marimba, kalimba, whistle, FM brass, FM bell, glockenspiel, additive bells, drum kit (kick, rim, brush, swish, snare, clap, hats, shaker, crash, tom, claves), formant "voice" |
| `music.py` | small sequencer (`Song`) + the three music loops |
| `sfx.py` | one-shot effects |
| `loops.py` | seamless SFX loops and stereo ambiences |
| `build_audio.py` | registry, post-processing, parallel build, ffmpeg encode, QA table |
| `analyze.py` | decodes the `.ogg` files and reports levels, short-term loudness spread, seam check |

Mono for SFX, stereo for music and ambience.

## Levels

| class | sounds | treatment |
|-------|--------|-----------|
| `sfx` | one-shots | DC-blocked, trailing silence trimmed, 1 ms / 15 ms fades, peak -3 dBFS. The loudest 100 ms window is capped at -11 dBFS RMS, so pure tones (horns, beeps, UI) peak a bit lower and don't jump out over percussive sounds. |
| `loop` | `scooter_motor`, `drift_loop`, `bridge_bell_loop` | mean removed, peak -3 dBFS. `scooter_motor` is capped at -20 dBFS RMS (it plays constantly) and `drift_loop` at -18. |
| `amb` | `ambience_city`, `ambience_night` | absolute RMS (-28 / -31 dBFS), limited to a -9 dBFS peak. Very subtle by design. |
| `music` | `music_*` | RMS matched (main -19.5, rush -18.5, night about -20.6 dBFS) and limited to a -6 dBFS peak (≤2.5 dB gain reduction). |

You can play everything at 0 dB, then trim per-bus in Godot. Suggested starting
points: music bus -4 dB, ambience bus -2 dB, motor `volume_db` around 0 (it is already quiet).

## Seamless loops

All loops are click-free at the wrap point:

* **Tonal parts** use frequencies (and LFO rates) that are integer multiples of
  1/loop-length, so they are exactly periodic (`scooter_motor` uses multiples of 0.5 Hz, `drift_loop` multiples of 2/3 Hz).
* **Noise parts** are rendered past the end and crossfaded back into the start
  (`loop_xfade`). The crossfade is linear when periodic material is present and equal-power for pure noise.
* **Events** (notes, drum hits, bell strikes, birds, crickets, water laps) are
  mixed into a buffer longer than the loop, and everything past the end is folded onto the start (`fold`).
  This includes note tails, echoes and reverb, so the music's last bar rings into its first bar.
  Timing jitter that pushes a downbeat before 0 wraps to the end. Filters and reverb run *before*
  the fold so their steady state is periodic, and the master limiter runs in circular mode.

`analyze.py` reports `seam/loc`: the |last-first| step divided by the largest
step within ±2 ms of the seam. All loops come out at ≤ ~1.1, so the seam can't be
told apart from its neighbourhood.

**Godot import:** `.ogg` files import with `loop = false`. Enable looping for
`scooter_motor`, `drift_loop`, `bridge_bell_loop`, `ambience_*` and `music_*`,
either in the Import dock (Loop on, offset 0) or in code
(`(stream as AudioStreamOggVorbis).loop = true`). Godot reads the exact length
from the Ogg granule position (verified headless, e.g. `bridge_bell_loop` = 44100 samples).
ffmpeg's decoder misreports the length of very short single-page Ogg files by
128 samples or so. That's a decoder quirk (analyze.py prints a note), not a problem with the file.

`scooter_motor` idles at about 110 Hz hum with a 660 Hz whine. Drive
`pitch_scale` from 0.8 to 2.0 with speed (and `volume_db` up a few dB with throttle).

## Music (all in F major, so cross-fading between tracks stays in key)

For Godot's interactive-music fields (`bpm`, `beat_count`, `bar_beats = 4`):

| track | BPM | bars / beats | length | feel |
|-------|-----|--------------|--------|------|
| `music_main` | 104 | 32 / 128 | 73.85 s | bossa / lo-fi city-pop |
| `music_rush` | 128 | 20 / 80 | 37.5 s | four-on-the-floor city-pop / disco |
| `music_night` | 64 | 16 / 64 | 60.0 s | dreamy, sparse, lots of reverb |

* **main**: form A A' B A''.
  * A: Fmaj9 Dm9 Gm9 C9 | Am7 D7 Gm9 C13.
  * A': same, cadencing Gm7-C7 to F6/9.
  * B: Bbmaj7 Am7 Gm7 Fmaj7 | Bbmaj7 A7 Dm7-G7 Gm7-C7.
  * Instruments: FM e-piano comping a bossa rhythm (rootless 9th voicings), soft pad, round bass (root/fifth with chromatic approach notes), rim clave, brushes, shaker and hats.
  * The marimba lead plays a sequenced motif (C-E-G answered a step higher by D-F-A). The B section switches to a whistle lead, and A'' doubles the marimba with glockenspiel.
* **rush**: Fmaj7 Am7 Bbmaj7 C7 ×2 | Dm7 Am7 Bbmaj7 Fmaj7 Gm7 Am7 Bbmaj7 C7sus-C7 | Gm7 Am7 Bbmaj7 C7 turnaround.
  * Off-beat e-piano stabs, octave disco bass, kick on every beat, clap and snare, 16th hats, open hats, claves, tom and snare fills, a noise riser into the loop point.
  * The marimba lead is doubled by whistle in R2 and by brass in the build.
* **night**: Fmaj9 Bbmaj9 Am7 Dm9 Gm9 Am7 Bbmaj7 C9sus | Dm9 Am7 Bbmaj9 Fmaj9 Gm9 Am7 Bbmaj7 C9sus.
  * Long e-piano chords, pad, a kalimba arpeggio in 8ths with echo, and a slow whistle melody (glockenspiel doubles it in the second half).
  * Very soft kick, brush swishes and shaker.

Notes are humanised (±6 ms timing, ±6% velocity, slight 16th swing). Each unique
note is rendered once and cached, then mixed at sample offsets.
