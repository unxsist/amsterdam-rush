"""music.py - the three background-music loops (all in F major).

A tiny sequencer: notes are rendered once per unique (instrument, pitch,
length, velocity) and cached, then mixed onto mono buses at sample offsets
modulo the loop length. Buses are panned / echoed / sent to a shared reverb,
and everything that rings past the loop end (note tails, echoes, reverb) is
folded back onto the start so the loop is seamless by construction.
"""

import math
import random

import instruments as I
from synth import (SR, add, biquad, db, feedback_delay, fold, limiter, lp1,
                   mix_into, normalize, ns, remove_mean, reverb, rms, shift,
                   to_db)

NOTE = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6,
        "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}

# rootless / colourful voicings (semitones above the root)
VOICING = {
    "maj7": [0, 4, 7, 11], "maj9": [4, 7, 11, 14], "69": [4, 9, 14, 19],
    "m7": [0, 3, 7, 10], "m9": [3, 7, 10, 14],
    "7": [0, 4, 7, 10], "9": [4, 10, 14, 19], "13": [4, 10, 14, 21],
    "7sus": [0, 5, 7, 10], "9sus": [5, 10, 14, 19],
}
# (third, seventh) for shell voicings / pads
SHELL = {
    "maj7": (4, 11), "maj9": (4, 11), "69": (4, 9), "m7": (3, 10), "m9": (3, 10),
    "7": (4, 10), "9": (4, 10), "13": (4, 10), "7sus": (5, 10), "9sus": (5, 10),
}


def parse(sym):
    root = sym[:2] if len(sym) > 1 and sym[1] in "b#" else sym[:1]
    return NOTE[root], sym[len(root):]


def voicing(sym, center=64.0):
    r, q = parse(sym)
    best, bc = None, 1e9
    for base in range(r + 24, r + 96, 12):
        notes = [base + i for i in VOICING[q]]
        c = sum(notes) / len(notes)
        if abs(c - center) < abs(bc - center):
            best, bc = notes, c
    return best


def in_range(m, lo, hi):
    while m < lo:
        m += 12
    while m > hi:
        m -= 12
    return m


def bass_note(sym, lo=38):
    return in_range(parse(sym)[0], lo, lo + 11)


def pad_notes(sym):
    r, q = parse(sym)
    root = in_range(r, 48, 59)
    third, sev = SHELL[q]
    return [root, root + sev, root + 12 + third]


# ------------------------------------------------------------------ engine

class Song:
    def __init__(self, bpm, bars, seed, swing=0.0, tail=6.0):
        self.spb = 60.0 / bpm
        self.bars = bars
        self.L = int(round(bars * 4 * self.spb * SR))
        self.N = self.L + ns(tail)
        self.rnd = random.Random(seed)
        self.swing = swing
        self.buses = {}
        self.cache = {}

    def bus(self, name):
        if name not in self.buses:
            self.buses[name] = [0.0] * self.N
        return self.buses[name]

    def render(self, key, fn, *args):
        if key not in self.cache:
            self.cache[key] = fn(*args)
        return self.cache[key]

    def place(self, bus, sig, bar, beat, gain=1.0, jitter=0.006, vjit=0.06):
        frac = beat % 0.5
        if abs(frac - 0.25) < 1e-6:  # swung 16ths
            beat += self.swing * 0.25
        t = (bar * 4 + beat) * self.spb
        if jitter:
            t += max(-2.5 * jitter, min(2.5 * jitter, self.rnd.gauss(0.0, jitter)))
        if vjit:
            gain *= max(0.5, 1.0 + self.rnd.gauss(0.0, vjit))
        i = int(round(t * SR)) % self.L
        mix_into(self.bus(bus), sig, i, gain)

    # -- helpers for pitched parts
    def chord(self, bus, notes, bar, beat, gate_beats, vel, gain=1.0, strum=0.007):
        g = round(gate_beats * 4) / 4.0
        vq = round(vel * 10) / 10.0
        key = ("ep", tuple(notes), g, vq)

        def make():
            out = [0.0] * 1
            for k, m in enumerate(notes):
                n = I.epiano(m, g * self.spb, vq)
                off = ns(k * strum)
                if len(out) < off + len(n):
                    out.extend([0.0] * (off + len(n) - len(out)))
                mix_into(out, n, off, 0.8 + 0.2 * (k == len(notes) - 1))
            return out
        sig = self.render(key, make)
        self.place(bus, sig, bar, beat, gain * vel / max(vq, 0.05))

    def note(self, bus, inst, m, bar, beat, gate_beats, vel, gain=1.0, jitter=0.006):
        g = round(gate_beats * 8) / 8.0
        vq = round(vel * 10) / 10.0
        fn = getattr(I, inst)
        sig = self.render((inst, m, g, vq), fn, m, g * self.spb, vq)
        self.place(bus, sig, bar, beat, gain * vel / max(vq, 0.05), jitter)

    def drum(self, bus, kind, bar, beat, vel, variants=1, jitter=0.004, **kw):
        v = self.rnd.randrange(variants)
        key = ("drum", kind, v, tuple(sorted(kw.items())))
        fn = getattr(I, kind)
        if kind in ("hat", "brush", "swish", "snare", "clap", "shaker", "crash"):
            sig = self.render(key, lambda: fn(1.0, seed=100 + v, **kw))
        else:
            sig = self.render(key, lambda: fn(1.0, **kw))
        self.place(bus, sig, bar, beat, vel, jitter)

    # -- mixdown
    def mixdown(self, spec, room=0.82, damp=0.35, rev_gain=1.0, target_rms=-19.0, ceiling=-6.0,
                air_db=0.0):
        N = self.N
        Lc, Rc, send = [0.0] * N, [0.0] * N, [0.0] * N
        for name, buf in self.buses.items():
            s = spec.get(name, {})
            g = s.get("gain", 1.0)
            p = s.get("pan", 0.0)
            a = (p + 1.0) * math.pi / 4.0
            gl, gr = math.cos(a) * g * math.sqrt(2), math.sin(a) * g * math.sqrt(2)
            Lc = [x + gl * y for x, y in zip(Lc, buf)]
            Rc = [x + gr * y for x, y in zip(Rc, buf)]
            rv = s.get("rev", 0.0) * g
            if rv:
                send = [x + rv * y for x, y in zip(send, buf)]
            e = s.get("echo")
            if e:  # (time_left_beats, time_right_beats, feedback, wet)
                tl, tr, fb, wet = e
                for t, side in ((tl, 0), (tr, 1)):
                    D = ns(t * self.spb)
                    w = shift(feedback_delay(buf, D, fb, N), D)
                    w = lp1(w, 3000)
                    k = wet * g
                    if side == 0:
                        Lc = [x + k * y for x, y in zip(Lc, w)]
                    else:
                        Rc = [x + k * y for x, y in zip(Rc, w)]
                    if rv:
                        send = [x + 0.5 * rv * wet * y for x, y in zip(send, w)]
        wl, wr = reverb(send, room=room, damp=damp, tail=0.0)
        Lc = [x + rev_gain * y for x, y in zip(Lc, wl)]
        Rc = [x + rev_gain * y for x, y in zip(Rc, wr)]
        if air_db:  # "air" high shelf; before folding so the loop stays exact
            Lc = biquad(Lc, "highshelf", 3500, 0.7, air_db)
            Rc = biquad(Rc, "highshelf", 3500, 0.7, air_db)
        Lc, Rc = fold(Lc, self.L), fold(Rc, self.L)
        Lc, Rc = remove_mean(Lc), remove_mean(Rc)
        level = math.sqrt((rms(Lc) ** 2 + rms(Rc) ** 2) / 2)
        g = db(target_rms) / max(level, 1e-9)
        Lc = [v * g for v in Lc]
        Rc = [v * g for v in Rc]
        out = limiter([Lc, Rc], ceiling - 0.2, release=0.15, circular=True)
        return tuple(normalize(out, ceiling))


def chord_at(chart, bar, beat):
    ch = chart[bar % len(chart)]
    return ch[0] if (len(ch) == 1 or beat < 2) else ch[1]


def approach(chart, bar, lo=38):
    """Chromatic approach note into the next bar's root (from below or above)."""
    cur = bass_note(chart[bar % len(chart)][-1], lo)
    nxt = bass_note(chart[(bar + 1) % len(chart)][0], lo)
    if nxt == cur:
        return in_range(cur + 7, lo, lo + 14)
    return nxt - 1 if (bar % 3) else nxt + 1


# ------------------------------------------------------------------ music_main
# F major, 104 BPM, 32 bars (~73.8 s): A A' B A''.

A = [["Fmaj9"], ["Dm9"], ["Gm9"], ["C9"], ["Am7"], ["D7"], ["Gm9"], ["C13"]]
A2 = [["Fmaj9"], ["Dm9"], ["Gm9"], ["C9"], ["Am7"], ["D7"], ["Gm7", "C7"], ["F69"]]
B = [["Bbmaj7"], ["Am7"], ["Gm7"], ["Fmaj7"], ["Bbmaj7"], ["A7"], ["Dm7", "G7"], ["Gm7", "C7"]]

# melodies: per bar [(beat, midi, length_beats), ...]
MEL_A = [
    [(0, 72, .5), (0.5, 76, .5), (1.5, 79, 1), (3, 77, .5), (3.5, 76, .5)],
    [(0, 74, .5), (0.5, 76, .5), (1, 77, 1), (2.5, 81, 1)],
    [(0, 74, .5), (0.5, 77, .5), (1.5, 81, 1), (3, 79, .5), (3.5, 77, .5)],
    [(0, 76, 1), (1, 74, .5), (1.5, 72, .5), (2, 74, 1.5)],
    [(0, 72, .5), (0.5, 76, .5), (1.5, 79, 1), (3, 81, .5), (3.5, 79, .5)],
    [(0, 78, 1), (1, 81, .5), (1.5, 84, 1), (3, 81, .5), (3.5, 78, .5)],
    [(0, 79, 1), (1, 77, .5), (1.5, 74, 1), (2.5, 69, .5), (3, 70, 1)],
    [(0, 72, .5), (0.5, 74, .5), (1, 76, 2)],
]
MEL_A2 = [
    [(0, 72, .5), (0.5, 76, .5), (1.5, 79, 1), (2.5, 81, .5), (3, 79, .5), (3.5, 76, .5)],
    [(0, 74, .5), (0.5, 76, .5), (1, 77, 1), (2.5, 81, .5), (3, 84, 1)],
    [(0, 74, .5), (0.5, 77, .5), (1.5, 81, 1), (2.5, 82, .5), (3, 81, .5), (3.5, 77, .5)],
    [(0, 76, 1), (1, 74, .5), (1.5, 72, .5), (2, 70, .5), (2.5, 72, 1.5)],
    [(0, 76, .5), (0.5, 79, .5), (1, 84, 1), (2.5, 81, .5), (3, 79, 1)],
    [(0, 78, .5), (0.5, 81, .5), (1, 86, 1), (2.5, 84, .5), (3, 81, 1)],
    [(0, 82, 1), (1, 81, .5), (1.5, 79, .5), (2, 76, 1), (3, 79, .5), (3.5, 76, .5)],
    [(0, 77, 2.5), (3, 72, .5), (3.5, 74, .5)],
]
MEL_B = [  # whistle
    [(0, 77, 1.5), (1.5, 81, 1), (2.5, 79, .5), (3, 77, 1)],
    [(0, 76, 2), (2, 72, 1), (3, 76, 1)],
    [(0, 74, 1.5), (1.5, 77, 1), (2.5, 82, 1.5)],
    [(0, 81, 3), (3, 79, .5), (3.5, 77, .5)],
    [(0, 77, 1.5), (1.5, 81, 1), (2.5, 84, 1.5)],
    [(0, 85, 1.5), (1.5, 81, 1), (2.5, 76, 1.5)],
    [(0, 77, 1), (1, 74, 1), (2, 71, 1), (3, 74, 1)],
    [(0, 70, 1), (1, 74, 1), (2, 76, 1), (3, 79, 1)],
]
MEL_A3_LAST = [(0, 72, .5), (0.5, 74, .5), (1, 76, .5), (1.5, 79, .5), (2, 81, 1), (3, 79, .5), (3.5, 76, .5)]


def music_main():
    S = Song(bpm=104, bars=32, seed=104, swing=0.10)
    chart = A + A2 + B + A
    sections = ["A"] * 8 + ["A2"] * 8 + ["B"] * 8 + ["A3"] * 8
    P1 = [(0, 1.25, .85), (1.5, 0.75, .62), (2.5, 0.5, .55), (3, 0.9, .72)]
    P2 = [(0, 1.25, .85), (1.5, 0.4, .6), (2, 1.25, .8), (3.5, 0.4, .58)]
    PB = [(0, 1.4, .78), (1.5, 2.3, .66)]
    for bar in range(32):
        sec = sections[bar]
        ch = chart[bar]
        # e-piano comping
        pat = P2 if len(ch) == 2 else (PB if sec == "B" else P1)
        for beat, gate, vel in pat:
            sym = chord_at(chart, bar, beat)
            S.chord("ep", voicing(sym, 63.5), bar, beat, gate, vel)
        # pad
        for k, sym in enumerate(ch):
            b0, dur = (0, 4) if len(ch) == 1 else (2 * k, 2)
            for m in pad_notes(sym):
                S.note("pad", "pad", m, bar, b0, dur - 0.1, 0.7, jitter=0)
        # bass
        r1 = bass_note(ch[0])
        if len(ch) == 2:
            bl = [(0, r1, 1.4, .95), (1.5, r1, .4, .55), (2, bass_note(ch[1]), 1.4, .9),
                  (3.5, approach(chart, bar), .4, .6)]
        elif sec == "B":
            bl = [(0, r1, 1.9, .95), (2, in_range(r1 + 7, 38, 52), 1.4, .8),
                  (3.5, approach(chart, bar), .4, .6)]
        else:
            bl = [(0, r1, 1.4, .95), (1.5, r1, .4, .55), (2, in_range(r1 + 7, 38, 52), 1.4, .85),
                  (3.5, approach(chart, bar), .4, .6)]
        for beat, m, gate, vel in bl:
            S.note("bass", "bass", m, bar, beat, gate, vel)
        # drums
        for beat, vel in ((0, 1.0), (1.5, .45), (2, .8), (3.5, .45)):
            S.drum("kick", "kick", bar, beat, vel)
        if sec != "B":
            for beat in (0, .75, 1.5, 2.5, 3.25):
                S.drum("rim", "rim", bar, beat, .55 if beat in (0, 2.5) else .42)
        if sec in ("A2", "B", "A3"):
            for beat in (1, 3):
                S.drum("snare", "brush", bar, beat, .75, variants=3)
        if sec == "B":
            for beat in (1.5, 3.5):
                S.drum("snare", "swish", bar, beat - 0.25, .35, variants=2)
        step = 0.25 if sec != "A" else 0.5
        b = 0.0
        while b < 4:
            acc = [1.0, .35, .62, .35][int(round(b / 0.25)) % 4]
            S.drum("shaker", "shaker", bar, b, .5 * acc, variants=4)
            b += step
        for beat in (0.5, 1.5, 2.5, 3.5):
            S.drum("hat", "hat", bar, beat, .42, variants=4)
        if bar % 2 == 1 and sec != "A":
            S.drum("hat", "hat", bar, 3.5, .25, tau=0.18)
        if bar % 8 == 0:
            S.drum("crash", "crash", bar, 0, .32 if bar else .22)
        if bar % 8 == 7:
            for k, beat in enumerate((3, 3.25, 3.5, 3.75)):
                S.drum("snare", "brush", bar, beat, .35 + .15 * k, variants=3)
        # lead
        if sec == "A":
            mel = MEL_A[bar % 8]
        elif sec == "A2":
            mel = MEL_A2[bar % 8]
        elif sec == "B":
            mel = MEL_B[bar % 8]
        else:
            mel = MEL_A[bar % 8] if bar % 8 != 7 else MEL_A3_LAST
        for i, (beat, m, ln) in enumerate(mel):
            vel = (.9 if beat in (0, 2) else .78 if beat == int(beat) else .7)
            if sec == "B":
                S.note("whistle", "whistle", m, bar, beat, ln * 0.95, vel)
            else:
                S.note("lead", "marimba", m, bar, beat, ln, vel)
                if sec == "A3":
                    S.note("glock", "glock", m + 12, bar, beat, 1.0, vel * 0.8)
    spec = {
        "ep": {"gain": .21, "pan": -.22, "rev": .35},
        "pad": {"gain": .10, "pan": .3, "rev": .6},
        "bass": {"gain": .50, "pan": 0.0, "rev": .05},
        "lead": {"gain": .52, "pan": .08, "rev": .3, "echo": (.75, 1.0, .25, .26)},
        "whistle": {"gain": .36, "pan": .05, "rev": .4, "echo": (.75, 1.5, .3, .3)},
        "glock": {"gain": .18, "pan": .25, "rev": .4},
        "kick": {"gain": .70},
        "rim": {"gain": .50, "pan": -.25, "rev": .2},
        "snare": {"gain": .50, "pan": .1, "rev": .3},
        "shaker": {"gain": .50, "pan": -.45, "rev": .1},
        "hat": {"gain": .48, "pan": .4, "rev": .1},
        "crash": {"gain": .45, "pan": .2, "rev": .2},
    }
    return S.mixdown(spec, room=0.82, damp=0.35, rev_gain=0.9, target_rms=-19.5, air_db=4.5)


# ------------------------------------------------------------------ music_rush
# F major, 128 BPM, 20 bars (37.5 s): R1 (8) R2 (8) turnaround (4).

R1 = [["Fmaj7"], ["Am7"], ["Bbmaj7"], ["C7"], ["Fmaj7"], ["Am7"], ["Bbmaj7"], ["C9"]]
R2 = [["Dm7"], ["Am7"], ["Bbmaj7"], ["Fmaj7"], ["Gm7"], ["Am7"], ["Bbmaj7"], ["C7sus", "C7"]]
RT = [["Gm7"], ["Am7"], ["Bbmaj7"], ["C7"]]

MEL_R1 = [
    [(0, 72, .5), (0.5, 77, .5), (1, 81, .5), (1.75, 79, .75), (2.5, 77, .5), (3, 76, 1)],
    [(0, 76, .5), (0.5, 79, .5), (1, 84, .75), (1.75, 81, .75), (2.5, 79, .5), (3, 76, .5), (3.5, 74, .5)],
    [(0, 74, .5), (0.5, 77, .5), (1, 81, .5), (1.5, 82, .25), (1.75, 81, .75), (2.5, 77, .5), (3, 74, 1)],
    [(0, 72, .5), (0.5, 76, .5), (1, 79, .5), (1.5, 82, 1), (2.5, 79, .5), (3, 76, .5), (3.5, 79, .5)],
    [(0, 72, .5), (0.5, 77, .5), (1, 81, .5), (1.75, 79, .75), (2.5, 77, .5), (3, 76, 1)],
    [(0, 76, .5), (0.5, 79, .5), (1, 84, .75), (1.75, 81, .75), (2.5, 79, .5), (3, 84, .5), (3.5, 86, .5)],
    [(0, 86, .75), (0.75, 84, .75), (1.5, 81, .5), (2, 77, .5), (2.5, 81, .5), (3, 79, 1)],
    [(0, 76, .5), (0.5, 74, .5), (1, 72, .5), (1.5, 76, .5), (2, 79, 2)],
]
MEL_R2 = [
    [(0, 81, 1.5), (1.5, 77, .5), (2, 74, .5), (2.5, 77, 1.5)],
    [(0, 76, 1.5), (1.5, 72, .5), (2, 69, .5), (2.5, 72, 1.5)],
    [(0, 74, .5), (0.5, 77, .5), (1, 81, 1), (2, 82, .5), (2.5, 81, .5), (3, 77, 1)],
    [(0, 76, 1.5), (1.5, 77, .5), (2, 72, 2)],
    [(0, 82, 1.5), (1.5, 81, .5), (2, 79, .5), (2.5, 77, 1.5)],
    [(0, 79, 1.5), (1.5, 76, .5), (2, 72, .5), (2.5, 76, 1.5)],
    [(0, 77, .5), (0.5, 81, .5), (1, 84, .5), (1.5, 86, .5), (2, 84, .5), (2.5, 81, .5), (3, 77, .5), (3.5, 81, .5)],
    [(0, 79, 1.5), (1.5, 77, .5), (2, 76, 1), (3, 79, 1)],
]
MEL_RT = [
    [(0, 74, .5), (0.75, 74, .25), (1, 77, .5), (1.75, 77, .25), (2, 79, .5), (2.75, 79, .25), (3, 82, 1)],
    [(0, 76, .5), (0.75, 76, .25), (1, 79, .5), (1.75, 79, .25), (2, 81, .5), (2.75, 81, .25), (3, 84, 1)],
    [(0, 77, .5), (0.75, 77, .25), (1, 81, .5), (1.75, 81, .25), (2, 84, .5), (2.75, 84, .25), (3, 86, 1)],
    [(0, 84, .25), (0.25, 82, .25), (0.5, 79, .25), (0.75, 76, .25), (1, 72, .5), (2, 76, .5),
     (2.5, 79, .5), (3, 82, .5), (3.5, 84, .5)],
]


def music_rush():
    S = Song(bpm=128, bars=20, seed=128, swing=0.0)
    chart = R1 + R2 + RT
    sections = ["R1"] * 8 + ["R2"] * 8 + ["T"] * 4
    stab = [(0, .3, .6), (0.5, .3, .85), (1.5, .3, .8), (2.5, .3, .85), (3, .25, .55), (3.5, .3, .8)]
    for bar in range(20):
        sec = sections[bar]
        ch = chart[bar]
        for beat, gate, vel in stab:
            sym = chord_at(chart, bar, beat)
            S.chord("ep", voicing(sym, 65), bar, beat, gate, vel, strum=0.003)
        for k, sym in enumerate(ch):
            b0, dur = (0, 4) if len(ch) == 1 else (2 * k, 2)
            for m in pad_notes(sym):
                S.note("pad", "pad", m, bar, b0, dur - 0.1, 0.8 if sec == "T" else 0.55, jitter=0)
        # bass: octave disco eighths (R1/T), syncopated (R2)
        r = bass_note(ch[0])
        if sec == "R2":
            r2 = bass_note(ch[-1])
            bl = [(0, r, .7, .95), (0.75, r, .2, .55), (1, r + 12, .45, .75), (1.5, r, .45, .7),
                  (2, r2, .7, .9), (2.75, r2, .2, .55), (3, r2 + 12, .45, .75), (3.5, approach(chart, bar), .45, .7)]
        else:
            bl = []
            for k in range(8):
                beat = k * 0.5
                rr = bass_note(chord_at(chart, bar, beat))
                m = rr + 12 if k % 2 else rr
                if k == 7:
                    m = approach(chart, bar)
                bl.append((beat, m, .42, .95 if k % 2 == 0 else .7))
        for beat, m, gate, vel in bl:
            S.note("bass", "bass", m, bar, beat, gate, vel)
        # drums
        for beat in range(4):
            S.drum("kick", "kick", bar, beat, 1.0 if beat % 2 == 0 else .88, tau=0.11, f_hi=170)
        for beat in (1, 3):
            S.drum("snare", "snare", bar, beat, .8, variants=3)
            S.drum("clap", "clap", bar, beat, .7, variants=2)
        for k in range(16):
            beat = k * 0.25
            S.drum("hat", "hat", bar, beat, [.45, .2, .62, .22][k % 4], variants=4, tau=0.025)
        if sec != "R1":
            for beat in (0.5, 1.5, 2.5, 3.5):
                S.drum("ohat", "hat", bar, beat, .4, variants=2, tau=0.14)
        for k in range(16):
            S.drum("shaker", "shaker", bar, k * 0.25, [.6, .3, .45, .3][k % 4], variants=4)
        for beat in (0, .75, 1.5, 2.5, 3):
            S.drum("perc", "claves", bar, beat, .45)
        if bar % 8 == 0:
            S.drum("crash", "crash", bar, 0, .5)
        if bar == 7:
            for k, beat in enumerate((3, 3.25, 3.5, 3.75)):
                S.drum("tom", "tom", bar, beat, .8, f=200 - 25 * k)
        if bar == 15:
            for k, beat in enumerate((2, 2.5, 3, 3.25, 3.5, 3.75)):
                S.drum("snare", "snare", bar, beat, .45 + .08 * k, variants=3)
        if bar == 18:
            for k in range(8):
                S.drum("snare", "snare", bar, k * .5, .35 + .04 * k, variants=3)
        if bar == 19:
            for k in range(16):
                S.drum("snare", "snare", bar, k * .25, .4 + .035 * k, variants=3)
        # lead
        mel = (MEL_R1 if sec == "R1" else MEL_R2 if sec == "R2" else MEL_RT)[bar % 8 if sec != "T" else bar - 16]
        for beat, m, ln in mel:
            vel = .92 if beat == int(beat) else .8
            S.note("lead", "marimba", m, bar, beat, ln, vel)
            if sec == "R2":
                S.note("whistle", "whistle", m - 12, bar, beat, ln * .9, vel * .8)
            if sec == "T":
                S.note("brass", "brass", m - 12, bar, beat, ln * .8, vel * .8)
    # riser over the last two bars
    from synth import noise, svf, env
    n = ns(8 * S.spb)
    fc = env([(0, 400.0), (8 * S.spb, 6000.0)], n, "exp")
    riser = svf(noise(n, 77), fc, 2.0, "bpn")
    am = env([(0, 0.0), (7.5 * S.spb, 1.0), (8 * S.spb, 0.0)], n)
    riser = [a * b for a, b in zip(riser, am)]
    mix_into(S.bus("fx"), riser, ns(72 * S.spb), 1.0)
    spec = {
        "ep": {"gain": .26, "pan": -.25, "rev": .25},
        "pad": {"gain": .10, "pan": .3, "rev": .5},
        "bass": {"gain": .52, "rev": .03},
        "lead": {"gain": .42, "pan": .1, "rev": .25, "echo": (.75, .5, .2, .2)},
        "whistle": {"gain": .31, "pan": -.1, "rev": .3},
        "brass": {"gain": .6, "pan": .15, "rev": .3},
        "kick": {"gain": .62},
        "snare": {"gain": .41, "pan": .05, "rev": .25},
        "clap": {"gain": 1.0, "pan": -.05, "rev": .3},
        "hat": {"gain": .42, "pan": .35},
        "ohat": {"gain": .30, "pan": .4, "rev": .1},
        "shaker": {"gain": .27, "pan": -.4},
        "perc": {"gain": .30, "pan": -.55, "rev": .2},
        "crash": {"gain": .45, "pan": .2, "rev": .2},
        "tom": {"gain": .35, "pan": -.1, "rev": .25},
        "fx": {"gain": .22, "pan": 0, "rev": .5},
    }
    return S.mixdown(spec, room=0.78, damp=0.4, rev_gain=0.8, target_rms=-18.5, air_db=2.5)


# ------------------------------------------------------------------ music_night
# F major, 64 BPM, 16 bars (60 s).

NA = [["Fmaj9"], ["Bbmaj9"], ["Am7"], ["Dm9"], ["Gm9"], ["Am7"], ["Bbmaj7"], ["C9sus"]]
NB = [["Dm9"], ["Am7"], ["Bbmaj9"], ["Fmaj9"], ["Gm9"], ["Am7"], ["Bbmaj7"], ["C9sus"]]
MEL_N = [
    [(0, 81, 2), (2, 79, 1), (3, 77, 1)],
    [(0, 74, 3), (3, 72, 1)],
    [(0, 76, 2), (2, 72, 1), (3, 74, 1)],
    [(0, 77, 3.5)],
    [(0, 81, 2), (2, 82, 1), (3, 81, 1)],
    [(0, 79, 2), (2, 76, 2)],
    [(0, 77, 1.5), (1.5, 74, 1.5), (3, 72, 1)],
    [(0, 74, 3.5)],
    [(0, 84, 2), (2, 81, 1), (3, 77, 1)],
    [(0, 79, 2), (2, 76, 2)],
    [(0, 77, 1), (1, 81, 1), (2, 84, 2)],
    [(0, 84, 1.5), (1.5, 81, .5), (2, 79, 2)],
    [(0, 77, 2), (2, 74, 1), (3, 77, 1)],
    [(0, 76, 3), (3, 72, 1)],
    [(0, 74, 2), (2, 77, 2)],
    [(0, 79, 2), (2, 77, 2)],
]


def music_night():
    S = Song(bpm=64, bars=16, seed=64, swing=0.15)
    chart = NA + NB
    arp_up = [0, 1, 2, 3, 4, 3, 2, 1]
    arp_alt = [0, 2, 1, 3, 2, 4, 3, 1]
    for bar in range(16):
        ch = chart[bar]
        sym = ch[0]
        S.chord("ep", voicing(sym, 62), bar, 0, 2.6, .5, strum=0.03)
        if bar % 2 == 1:
            S.chord("ep", voicing(sym, 62), bar, 2.5, 1.4, .35, strum=0.02)
        for m in pad_notes(sym):
            S.note("pad", "pad", m, bar, 0, 3.9, 0.8, jitter=0)
        r = bass_note(sym, 36)
        S.note("bass", "bass", r, bar, 0, 2.4, .85)
        S.note("bass", "bass", in_range(r + 7, 36, 50), bar, 2.5, 1.3, .6)
        # kalimba arpeggio in 8ths over the voicing (+ octave of the lowest note)
        v = sorted(voicing(sym, 70))
        tones = v + [v[0] + 12]
        pat = arp_up if bar < 8 else arp_alt
        for k, idx in enumerate(pat):
            S.note("kal", "kalimba", tones[idx], bar, k * 0.5, .5, .62 if k % 2 == 0 else .5)
        # very soft drums
        S.drum("kick", "kick", bar, 0, .6, tau=0.15)
        S.drum("kick", "kick", bar, 2.5, .35, tau=0.15)
        for beat in (1, 3):
            S.drum("snare", "swish", bar, beat - 0.2, .5, variants=3, dur=0.4)
            S.drum("snare", "brush", bar, beat, .3, variants=3)
        for k in range(8):
            S.drum("shaker", "shaker", bar, k * 0.5, .45 if k % 2 else .3, variants=4)
        if bar % 4 == 3:
            S.drum("rim", "rim", bar, 3.5, .3)
        for beat, m, ln in MEL_N[bar]:
            S.note("whistle", "whistle", m, bar, beat, ln * .97, .8, jitter=0.01)
            if bar >= 8:
                S.note("glock", "glock", m + 12, bar, beat, 1.5, .5)
    spec = {
        "ep": {"gain": .30, "pan": -.2, "rev": .5},
        "pad": {"gain": .11, "pan": .25, "rev": .7},
        "bass": {"gain": .40, "rev": .05},
        "kal": {"gain": .30, "pan": .35, "rev": .4, "echo": (1.5, .75, .3, .35)},
        "whistle": {"gain": .30, "pan": 0, "rev": .55, "echo": (1.5, 1.0, .35, .3)},
        "glock": {"gain": .20, "pan": -.3, "rev": .6},
        "kick": {"gain": .50},
        "snare": {"gain": .40, "pan": .1, "rev": .4},
        "shaker": {"gain": .28, "pan": -.4, "rev": .2},
        "rim": {"gain": .27, "pan": -.3, "rev": .5},
    }
    return S.mixdown(spec, room=0.88, damp=0.45, rev_gain=1.1, target_rms=-21.0, air_db=3.5)
