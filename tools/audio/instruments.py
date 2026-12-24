"""instruments.py - note-level instrument voices built from synth.py.

Every function returns a mono list peaking around 1.0 (before velocity) so
mix levels can be set at the bus level. Pitched instruments take MIDI notes.
"""

import math
import random

from synth import (SR, TAU, _sin, adsr, additive, decay, env, fade, fm, lp1,
                   make_table, mtof, noise, ns, osc, perc, phase, ramp, scale,
                   softclip, svf, wt, biquad, hp1, mul)


# ------------------------------------------------------------ pitched

def epiano(m, gate, vel=0.8, release=0.35):
    """Rhodes-ish FM e-piano: 1:1 carrier/modulator with fast-decaying index
    plus a short high 'tine' partial."""
    f = mtof(m)
    n = ns(gate + release)
    # brighter on harder hits, a little darker up high
    i0 = (0.8 + 1.8 * vel) * min(1.0, (440.0 / f) ** 0.25)
    idx = [0.25 + i0 * v for v in decay(n, 0.10)]
    body = fm(f, n, 1.0, idx)
    tau = 1.6 * (261.6 / f) ** 0.45
    amp = [a * b for a, b in zip(adsr(gate, 0.002, 0.6, 0.55, release), decay(n, tau))]
    out = [b * a for b, a in zip(body, amp)]
    tf = f * 7.0
    if tf < 15000:
        nt = min(n, ns(0.12))
        tine = [0.18 * vel * _sin(p) * e for p, e in zip(phase(tf, nt), decay(nt, 0.018))]
        out[:nt] = [a + b for a, b in zip(out[:nt], tine)]
    # gentle second-harmonic warmth (bark)
    return softclip(out, 1.2)


_PAD_TBL = make_table([(1, 1.0), (2, 0.42), (3, 0.2), (4, 0.1), (5, 0.05), (6, 0.025)])


def pad(m, gate, vel=0.7, attack=0.35, release=0.9):
    """Warm detuned wavetable pad."""
    f = mtof(m)
    n = ns(gate + release)
    a = wt(_PAD_TBL, f * 1.0035, n)
    b = wt(_PAD_TBL, f * 0.9965, n, 1300.0)
    e = adsr(gate, attack, 0.5, 0.85, release)
    return [(x + y) * 0.5 * g * vel for x, y, g in zip(a, b, e)]


def bass(m, gate, vel=0.8, release=0.07):
    """Round finger-ish bass: sine + decaying 2nd/3rd harmonics, saturated."""
    f = mtof(m)
    n = ns(gate + release)
    ph = phase(f, n)
    h = decay(n, 0.16)
    out = [_sin(p) + hv * (0.55 * _sin(2 * p) + 0.22 * _sin(3 * p) + 0.08 * _sin(4 * p)) + 0.18 * _sin(2 * p)
           for p, hv in zip(ph, h)]
    e = adsr(gate, 0.004, 0.35, 0.72, release)
    out = [v * g * vel for v, g in zip(out, e)]
    return softclip(out, 1.6)


def marimba(m, gate=0.6, vel=0.8, bright=1.0):
    """Marimba/kalimba-like mallet: fundamental + fast-decaying 4th and 10th
    partials + a soft mallet click."""
    f = mtof(m)
    tau = 0.42 * (523.0 / f) ** 0.5
    dur = min(max(gate, 0.15) + 0.25, tau * 5)
    n = ns(dur)
    ph = phase(f, n)
    e1 = decay(n, tau)
    e4 = decay(n, tau * 0.16)
    e10 = decay(n, 0.010)
    a4 = 0.35 * bright * vel
    a10 = 0.14 * bright * vel if f * 9.9 < 16000 else 0.0
    out = [a * _sin(p) + b * a4 * _sin(3.99 * p) + c * a10 * _sin(9.9 * p)
           for p, a, b, c in zip(ph, e1, e4, e10)]
    # mallet thump
    nc = min(n, ns(0.006))
    clk = lp1(noise(nc, m), 2500)
    for i in range(nc):
        out[i] += 0.25 * vel * clk[i] * (1 - i / nc)
    out = [v * vel for v in out]
    return fade(out, 0.0008, 0.03)


def kalimba(m, gate=0.6, vel=0.8):
    """Kalimba: fundamental + inharmonic 5.4x tine partial, short."""
    f = mtof(m)
    tau = 0.55 * (523.0 / f) ** 0.4
    n = ns(min(gate + 0.4, tau * 5))
    ph = phase(f, n)
    e1 = decay(n, tau)
    e2 = decay(n, 0.05)
    a2 = 0.3 if f * 5.4 < 16000 else 0.0
    out = [vel * (a * _sin(p) + b * a2 * _sin(5.4 * p) + 0.12 * a * _sin(2 * p))
           for p, a, b in zip(ph, e1, e2)]
    return fade(out, 0.0006, 0.03)


def whistle(m, gate, vel=0.8, release=0.14, vib=0.006):
    """Soft whistle/flute-like sine lead with delayed vibrato."""
    f = mtof(m)
    n = ns(gate + release)
    t_on = min(0.25, gate * 0.5)
    vdepth = env([(0, 0.0), (t_on, 0.0), (t_on + 0.3, vib)], n)
    vibr = [1.0 + d * _sin(TAU * 5.3 * i / SR) for i, d in enumerate(vdepth)]
    # tiny scoop up into the note
    scoop = env([(0, 0.985), (0.05, 1.0)], n)
    fr = [f * a * b for a, b in zip(vibr, scoop)]
    ph = phase(fr, n)
    tone = [_sin(p) + 0.08 * _sin(2 * p) + 0.03 * _sin(3 * p) for p in ph]
    breath = svf(noise(n, int(m * 7)), f * 2, 2.0, "bpn")
    e = adsr(gate, 0.035, 0.3, 0.85, release)
    return [(t + 0.06 * b) * g * vel for t, b, g in zip(tone, breath, e)]


def brass(m, gate, vel=0.85, release=0.12):
    """FM brass: 1:1 PM with index following the amplitude envelope."""
    f = mtof(m)
    n = ns(gate + release)
    e = adsr(gate, 0.03, 0.25, 0.8, release)
    vib = [1 + 0.004 * _sin(TAU * 5.5 * i / SR) * min(1.0, i / (0.25 * SR)) for i in range(n)]
    fr = [f * v for v in vib]
    ph = phase(fr, n)
    out = [_sin(p + (0.6 + 2.4 * g * vel) * _sin(p)) * g * vel for p, g in zip(ph, e)]
    return lp1(out, 5000)


def bell(f, dur=1.5, vel=0.8, ratio=3.5, index=3.0, tau=0.7, itau=0.25):
    """FM bell: carrier:modulator 1:ratio, decaying index."""
    n = ns(dur)
    idx = [index * vel * v for v in decay(n, itau)]
    out = fm(f, n, ratio, idx)
    return fade([v * a * vel for v, a in zip(out, decay(n, tau))], 0.0005, 0.05)


def glock(m, dur=1.0, vel=0.8):
    f = mtof(m)
    n = ns(dur)
    ph = phase(f, n)
    e = decay(n, 0.45)
    e2 = decay(n, 0.08)
    a2 = 0.25 if f * 2.76 < 16000 else 0.0
    out = [vel * (a * _sin(p) + b * a2 * _sin(2.76 * p)) for p, a, b in zip(ph, e, e2)]
    return fade(out, 0.0005, 0.04)


def partial_bell(f, parts, dur, vel=1.0, seed=0):
    """Additive inharmonic bell: parts = [(ratio, amp, tau), ...]."""
    n = ns(dur)
    out = [0.0] * n
    rnd = random.Random(seed)
    for r, a, tau in parts:
        fr = f * r
        if fr > 18000:
            continue
        ph0 = rnd.random() * TAU
        out = [o + a * _sin(p) * d for o, p, d in zip(out, phase(fr, n, ph0), decay(n, tau))]
    return fade([v * vel for v in out], 0.0005, 0.04)


# ------------------------------------------------------------ drums

def kick(vel=1.0, f_hi=150.0, f_lo=50.0, tau=0.13, dur=0.38, click=0.3):
    n = ns(dur)
    fr = [f_lo + (f_hi - f_lo) * v for v in decay(n, 0.03)]
    body = [_sin(p) for p in phase(fr, n)]
    amp = perc(dur, 0.001, tau)
    out = [b * a for b, a in zip(body, amp)]
    nc = ns(0.004)
    c = lp1(noise(nc, 11), 4000)
    for i in range(nc):
        out[i] += click * c[i] * (1 - i / nc)
    return [v * vel for v in softclip(out, 1.3)]


def rim(vel=1.0):
    """Cross-stick / rim click: woody tone + band noise."""
    dur = 0.08
    n = ns(dur)
    tone = [_sin(p) * e for p, e in zip(phase(1700.0, n), decay(n, 0.010))]
    tone2 = [_sin(p) * e for p, e in zip(phase(520.0, n), decay(n, 0.018))]
    nz = svf(noise(n, 5), 2500, 1.5, "bpn")
    nz = [v * e for v, e in zip(nz, decay(n, 0.008))]
    out = [0.5 * a + 0.6 * b + 0.8 * c for a, b, c in zip(tone, tone2, nz)]
    return fade([v * vel for v in out], 0.0003, 0.01)


def brush(vel=1.0, seed=1, dur=0.28, tau=0.09):
    """Brushed snare tap."""
    n = ns(dur)
    nz = svf(noise(n, seed), 3200, 0.6, "bpn")
    e = perc(dur, 0.004, tau)
    body = [_sin(p) * d for p, d in zip(phase(200.0, n), decay(n, 0.03))]
    return [vel * (a * b + 0.15 * c) for a, b, c in zip(nz, e, body)]


def swish(vel=1.0, seed=2, dur=0.35):
    """Brush sweep: noise with a slow attack."""
    n = ns(dur)
    nz = svf(noise(n, seed), 4000, 0.7, "bpn")
    e = env([(0, 0.0), (dur * 0.45, 1.0), (dur, 0.0)], n)
    return [vel * a * b for a, b in zip(nz, e)]


def snare(vel=1.0, seed=3):
    dur = 0.25
    n = ns(dur)
    nz = biquad(noise(n, seed), "hp", 1500, 0.7)
    nz = [v * e for v, e in zip(nz, perc(dur, 0.001, 0.07))]
    fr = [180 + 60 * v for v in decay(n, 0.02)]
    tone = [_sin(p) * e for p, e in zip(phase(fr, n), decay(n, 0.05))]
    return [vel * (0.8 * a + 0.55 * b) for a, b in zip(nz, tone)]


def clap(vel=1.0, seed=4):
    dur = 0.3
    n = ns(dur)
    nz = svf(noise(n, seed), 1300, 1.2, "bpn")
    e = [0.0] * n
    for k, t0 in enumerate((0.0, 0.011, 0.022)):
        i0 = ns(t0)
        for i, v in enumerate(decay(ns(0.012), 0.004)):
            if i0 + i < n:
                e[i0 + i] = max(e[i0 + i], v)
    tail = [0.0] * ns(0.03) + decay(n - ns(0.03), 0.07)
    e = [max(a, 0.6 * b) for a, b in zip(e, tail)]
    return fade([vel * a * b for a, b in zip(nz, e)], 0.0002, 0.02)


def hat(vel=1.0, seed=6, tau=0.03, dur=None, fc=7500):
    """Closed (short tau) or open (long tau) hi-hat: high-passed noise +
    a little metallic square cluster."""
    dur = dur or max(0.06, tau * 6)
    n = ns(dur)
    nz = noise(n, seed)
    metal = additive(phase(410.0, n), [(1, 0.3), (1.47, 0.3), (1.95, 0.25), (2.6, 0.25), (3.3, 0.2)])
    x = [a + 0.25 * b for a, b in zip(nz, metal)]
    x = biquad(biquad(x, "hp", fc, 0.7), "hp", fc, 0.7)
    e = perc(dur, 0.0006, tau)
    return [vel * a * b for a, b in zip(x, e)]


def shaker(vel=1.0, seed=7):
    dur = 0.09
    n = ns(dur)
    nz = svf(noise(n, seed), 6000, 0.8, "bpn")
    e = env([(0, 0.0), (0.012, 1.0), (0.03, 0.5), (dur, 0.0)], n)
    return [vel * a * b for a, b in zip(nz, e)]


def crash(vel=1.0, seed=8, dur=1.8):
    n = ns(dur)
    nz = noise(n, seed)
    metal = additive(phase(330.0, n), [(1, 0.2), (1.41, 0.2), (2.23, 0.2), (2.71, 0.15), (3.67, 0.15)])
    x = [a + 0.3 * b for a, b in zip(nz, metal)]
    x = biquad(x, "hp", 4500, 0.7)
    x = lp1(x, 11000)
    e = perc(dur, 0.002, dur * 0.28)
    return [vel * a * b for a, b in zip(x, e)]


def tom(vel=1.0, f=140.0):
    dur = 0.35
    n = ns(dur)
    fr = [f * (1 + 0.5 * v) for v in decay(n, 0.04)]
    out = [_sin(p) * e for p, e in zip(phase(fr, n), perc(dur, 0.001, 0.12))]
    return [vel * v for v in out]


def claves(vel=1.0, f=2400.0):
    n = ns(0.06)
    return fade([vel * _sin(p) * e for p, e in zip(phase(f, n), decay(n, 0.012))], 0.0003, 0.005)


# ------------------------------------------------------------ voice-ish

FORMANTS = {  # (F1, F2, F3) in Hz, rough cartoon vowels
    "a": (750, 1150, 2600), "e": (530, 1850, 2500), "i": (300, 2300, 3000),
    "o": (480, 850, 2500), "u": (320, 800, 2400), "ae": (650, 1700, 2500),
}


def vocal(f0_env, vowels, dur, breath=0.05, seed=0):
    """Formant blip: band-limited glottal saw through three swept band-passes.

    f0_env: [(t, Hz)...] (exp interpolation); vowels: [(t, vowel), ...]."""
    n = ns(dur)
    f0 = env(f0_env, n, "exp")
    ph = phase(f0, n)
    src = additive(ph, [(k, 1.0 / k ** 1.1) for k in range(1, 22)])
    src = [s + breath * v for s, v in zip(src, noise(n, seed))]
    out = [0.0] * n
    for j, (gain, q) in enumerate(((1.0, 6.0), (0.55, 9.0), (0.18, 11.0))):
        pts = [(t, FORMANTS[v][j]) for t, v in vowels]
        if pts[-1][0] < dur:
            pts.append((dur, pts[-1][1]))
        fc = env(pts, n, "exp")
        y = svf(src, fc, q, "bpn")
        out = [o + gain * v for o, v in zip(out, y)]
    return out
