"""sfx.py - one-shot sound effects. Each function returns a mono list.

Level / DC / edge fades are handled in build_audio.py, so recipes here only
care about timbre and relative balance of their layers.
"""

import math
import random

import instruments as I
from synth import (SR, TAU, _sin, add, additive, biquad, crackle, decay, env,
                   fade, hp1, lp1, mix, mix_into, mtof, noise, ns, osc, perc,
                   phase, ramp, reverb, scale, softclip, svf)


def _tone(kind, f, dur, amp_pts, nh=12, bright=1.0):
    """Oscillator with frequency (const or [(t, Hz)] exp env) and amp env."""
    n = ns(dur)
    fr = f if isinstance(f, (int, float)) else env(f, n, "exp")
    x = osc(kind, fr, n, nh=nh, bright=bright)
    return [a * b for a, b in zip(x, env(amp_pts, n))]


def _with_reverb(x, wet=0.25, room=0.75, damp=0.4, tail=1.0):
    wl, wr = reverb(x, room=room, damp=damp, tail=tail)
    return add(x, [(a + b) * 0.5 * wet for a, b in zip(wl, wr)])


def _sparkles(dur, count, t0, t1, fmin=3000, fmax=7000, seed=1, amp=0.3):
    rnd = random.Random(seed)
    out = [0.0] * ns(dur)
    for k in range(count):
        t = rnd.uniform(t0, t1)
        f = rnd.uniform(fmin, fmax)
        d = rnd.uniform(0.05, 0.14)
        n = ns(d)
        p = [_sin(v) * e for v, e in zip(phase(f, n), decay(n, d / 4))]
        mix_into(out, fade(p, 0.001, 0.01), ns(t), amp * rnd.uniform(0.5, 1.0) * (1 - 0.5 * (t - t0) / max(1e-3, t1 - t0)))
    return out


# ------------------------------------------------------------------ horns

def horn_meep():
    def meep(dur=0.13):
        n = ns(dur)
        f = env([(0, 0.8), (0.03, 1.0), (dur, 0.985)], n, "exp")
        a = osc("pulse25", [700 * v for v in f], n, nh=14)
        b = osc("pulse25", [882 * v for v in f], n, nh=12)
        x = [p + 0.8 * q for p, q in zip(a, b)]
        x = add(scale(svf(x, 1500, 2.0, "bpn"), 0.8), scale(lp1(x, 2200), 0.5))
        e = env([(0, 0), (0.008, 1.0), (dur - 0.03, 0.85), (dur, 0.0)], n)
        return [v * g for v, g in zip(x, e)]
    m = meep()
    return mix((m, 0.0, 1.0), (m, 0.19, 1.0))


def horn_honk():
    dur = 0.5
    n = ns(dur)
    f = env([(0, 240), (0.04, 330), (0.3, 320), (0.42, 290), (dur, 230)], n, "exp")
    wob = [1 + 0.03 * _sin(TAU * 17 * i / SR) for i in range(n)]
    f = [a * b for a, b in zip(f, wob)]
    x = osc("saw", f, n, nh=30)
    rasp = svf(noise(n, 3), 1200, 1.0, "bpn")
    x = [a + 0.25 * b for a, b in zip(x, rasp)]
    y = add(scale(svf(x, 950, 4.0, "bpn"), 1.0), scale(svf(x, 2400, 5.0, "bpn"), 0.45))
    y = add(y, scale(lp1(x, 600), 0.4))
    e = env([(0, 0), (0.02, 1.0), (0.1, 0.8), (0.38, 0.75), (dur, 0.0)], n)
    return softclip([v * g * 1.5 for v, g in zip(y, e)], 1.5)


def car_horn():
    dur = 0.36
    n = ns(dur)
    f = env([(0, 1.0), (0.26, 1.0), (dur, 0.96)], n, "exp")
    a = osc("square", [415 * v for v in f], n, nh=12, bright=0.9)
    b = osc("square", [523 * v for v in f], n, nh=10, bright=0.9)
    x = [p + q for p, q in zip(a, b)]
    x = add(lp1(x, 1800), scale(svf(x, 1100, 3, "bpn"), 0.6))
    e = env([(0, 0), (0.012, 1.0), (dur - 0.06, 0.9), (dur, 0)], n)
    return softclip([v * g for v, g in zip(x, e)], 1.4)


def boat_horn():
    dur = 2.0
    n = ns(dur)
    glide = env([(0, 0.95), (0.18, 1.0), (dur, 1.0)], n, "exp")
    vib = [1 + 0.003 * _sin(TAU * 4.2 * i / SR) for i in range(n)]
    f = [a * b for a, b in zip(glide, vib)]
    a = osc("saw", [110 * v for v in f], n, nh=40)
    b = osc("saw", [138.6 * v for v in f], n, nh=32)
    sub = [_sin(p) for p in phase([55 * v for v in f], n)]
    x = [p + 0.8 * q + 0.6 * s for p, q, s in zip(a, b, sub)]
    x = biquad(biquad(x, "lp", 750, 0.9), "lp", 900, 0.7)
    x = add(x, scale(svf(x, 420, 3, "bpn"), 0.5))
    e = env([(0, 0), (0.15, 0.9), (0.4, 1.0), (1.45, 0.95), (dur, 0.0)], n)
    x = [v * g for v, g in zip(x, e)]
    return _with_reverb(x, 0.35, 0.85, 0.5, 1.2)


# ------------------------------------------------------------------ bells

BIKE_PARTS = [(1.0, 1.0, 0.55), (1.0045, 0.8, 0.5), (1.52, 0.35, 0.3), (2.37, 0.4, 0.18),
              (2.405, 0.25, 0.2), (3.6, 0.15, 0.08)]


def bike_bell(f0=2350.0):
    out = [0.0] * ns(1.25)
    for base in (0.0, 0.3):
        for k, (dt, v) in enumerate(((0, 1.0), (0.034, 0.7), (0.068, 0.85), (0.102, 0.6))):
            s = I.partial_bell(f0, BIKE_PARTS, 0.95, v, seed=k + int(base * 10))
            tick = [x * e for x, e in zip(biquad(noise(ns(0.004), k), "hp", 4000), decay(ns(0.004), 0.001))]
            mix_into(out, s, ns(base + dt), 0.6)
            mix_into(out, tick, ns(base + dt), 0.4 * v)
    return out


TRAM_PARTS = [(0.5, 0.45, 1.2), (1.0, 1.0, 0.9), (1.19, 0.5, 0.6), (1.5, 0.35, 0.5), (2.0, 0.55, 0.45),
              (2.52, 0.3, 0.3), (2.66, 0.25, 0.25), (3.01, 0.2, 0.2), (4.1, 0.12, 0.12)]


def tram_bell():
    out = [0.0] * ns(1.9)
    for k, t in enumerate((0.0, 0.27)):
        s = I.partial_bell(620.0, TRAM_PARTS, 1.6, 1.0 - 0.1 * k, seed=k)
        clang = [x * e for x, e in zip(svf(noise(ns(0.01), 9 + k), 3000, 2, "bpn"), decay(ns(0.01), 0.002))]
        mix_into(out, s, ns(t), 0.7)
        mix_into(out, clang, ns(t), 0.3)
    return out


def _bridge_strike(seed=0):
    parts = [(1.0, 1.0, 0.42), (1.006, 0.6, 0.4), (2.32, 0.5, 0.22), (4.25, 0.3, 0.1), (6.63, 0.15, 0.05)]
    s = I.partial_bell(950.0, parts, 1.4, 1.0, seed=seed)
    clang = [x * e for x, e in zip(svf(noise(ns(0.008), seed + 3), 2600, 2, "bpn"), decay(ns(0.008), 0.0015))]
    mix_into(s, clang, 0, 0.4)
    return s


# ------------------------------------------------------------------ order flow

def pickup():
    a = I.marimba(81, 0.15, 0.85)
    b = I.marimba(88, 0.4, 1.0)
    sp = _tone("sine", 2637, 0.3, [(0, 0), (0.003, 1), (0.3, 0)])
    # paper-bag rustle: band noise chopped by random grains
    n = ns(0.3)
    grains = lp1([abs(v) for v in crackle(n, 260, 5)], 300)
    gpk = max(grains) or 1.0
    rust = svf(noise(n, 6), 4200, 0.9, "bpn")
    rust = [v * g / gpk for v, g in zip(rust, grains)]
    rust = [v * e for v, e in zip(rust, env([(0, 1), (0.3, 0)], n))]
    return mix((rust, 0.0, 0.35), (a, 0.02, 0.8), (b, 0.1, 0.9), (sp, 0.1, 0.12), n=ns(0.75))


def deliver():
    # "ka" - register drawer clack
    n = ns(0.04)
    ka = [v * e for v, e in zip(svf(noise(n, 1), 2400, 2.5, "bpn"), decay(n, 0.008))]
    thunk = [_sin(p) * e for p, e in zip(phase(170.0, n), decay(n, 0.012))]
    # "ching" - bright cash bell with shimmer
    ching = I.partial_bell(2200.0, [(1, 1, 0.45), (1.004, 0.7, 0.42), (2.76, 0.45, 0.2), (5.4, 0.2, 0.08)], 1.0, 1.0, 3)
    ching2 = I.partial_bell(2640.0, [(1, 1, 0.35), (2.76, 0.4, 0.15)], 0.8, 0.7, 4)
    shimmer = [v * e for v, e in zip(biquad(noise(ns(0.5), 2), "hp", 6000), decay(ns(0.5), 0.12))]
    out = mix((ka, 0, 0.6), (thunk, 0, 0.5), (ching, 0.05, 0.5), (ching2, 0.08, 0.35), (shimmer, 0.05, 0.12),
              n=ns(1.6))
    for k, m in enumerate((77, 81, 84, 89)):
        t = 0.26 + 0.075 * k
        mix_into(out, I.glock(m, 0.9 if k < 3 else 1.2, 0.8 + 0.05 * k), ns(t), 0.45)
        mix_into(out, I.marimba(m - 12, 0.3, 0.7), ns(t), 0.3)
    return out


def five_star():
    out = [0.0] * ns(1.9)
    for k, m in enumerate((84, 86, 89, 93, 96)):
        t = 0.055 * k
        mix_into(out, I.glock(m, 1.0, 0.85), ns(t), 0.45)
        mix_into(out, I.bell(mtof(m), 0.8, 0.6, ratio=3.5, index=1.2, tau=0.3), ns(t), 0.2)
    # shimmering F6/9 chord with tremolo
    n = ns(1.5)
    trem = [0.75 + 0.25 * _sin(TAU * 7 * i / SR) for i in range(n)]
    for m in (89, 93, 96, 98):
        s = [_sin(p) * e * t for p, e, t in zip(phase(mtof(m), n), perc(1.5, 0.05, 0.45), trem)]
        mix_into(out, s, ns(0.28), 0.12)
    mix_into(out, _sparkles(1.9, 18, 0.25, 1.3, 3500, 8000, 5, 0.35), 0, 1.0)
    return out


def order_new():
    out = [0.0] * ns(0.9)
    blip = _tone("sine", [(0, 500), (0.05, 950)], 0.07, [(0, 0), (0.005, 1), (0.07, 0)])
    mix_into(out, blip, 0, 0.5)
    for t, m, d in ((0.05, 88, 0.35), (0.14, 93, 0.75)):
        b = I.bell(mtof(m), d, 0.9, ratio=2.0, index=1.6, tau=d / 3, itau=0.06)
        mix_into(out, b, ns(t), 0.6)
        mix_into(out, I.marimba(m - 12, 0.3, 0.7), ns(t), 0.35)
    return out


def order_ready():
    parts = [(1.0, 1.0, 0.7), (1.003, 0.5, 0.65), (2.74, 0.18, 0.25), (5.2, 0.06, 0.1)]
    d = I.partial_bell(1318.5, parts, 1.6, 1.0, seed=2)
    return lp1(d, 6000)


def order_expired():
    out = [0.0] * ns(1.35)
    notes = ((0.0, 55, 0.2), (0.22, 54, 0.2), (0.44, 53, 0.2), (0.66, 52, 0.6))
    for k, (t, m, d) in enumerate(notes):
        n = ns(d)
        last = k == 3
        f = mtof(m)
        vib = [1 + (0.02 * _sin(TAU * 6 * i / SR) * min(1, i / (0.15 * SR)) if last else 0) for i in range(n)]
        droop = env([(0, 1.0), (d * 0.7, 1.0), (d, 0.97 if last else 0.99)], n, "exp")
        fr = [f * a * b for a, b in zip(vib, droop)]
        x = osc("saw", fr, n, nh=14)
        wah = env([(0, 300.0), (0.05, 1400.0), (d, 450.0)], n, "exp")
        x = svf(x, wah, 2.5, "lp")
        e = env([(0, 0), (0.015, 1), (d - 0.05, 0.8), (d, 0)], n)
        mix_into(out, [v * g for v, g in zip(x, e)], ns(t), 0.8)
    return out


# ------------------------------------------------------------------ bumps

def _thud(f_hi, f_lo, tau, dur, seed=0):
    n = ns(dur)
    fr = [f_lo + (f_hi - f_lo) * v for v in decay(n, 0.025)]
    body = [_sin(p) * e for p, e in zip(phase(fr, n), perc(dur, 0.001, tau))]
    knock = [v * e for v, e in zip(svf(noise(n, seed), 900, 1.5, "bpn"), decay(n, 0.012))]
    return [a + 0.5 * b for a, b in zip(body, knock)]


def _boing(f0, dur, depth, rate=13.0, fall=0.75):
    n = ns(dur)
    centre = env([(0, f0), (dur, f0 * fall)], n, "exp")
    dep = decay(n, dur * 0.35, depth)
    fr = [c * (1 + d * _sin(TAU * rate * i / SR)) for i, (c, d) in enumerate(zip(centre, dep))]
    x = [_sin(p) + 0.2 * _sin(2 * p) for p in phase(fr, n)]
    return [v * e for v, e in zip(x, perc(dur, 0.004, dur * 0.3))]


def bonk():
    return mix((_thud(130, 45, 0.08, 0.3, 1), 0, 1.0), (_boing(270, 0.6, 0.22), 0.012, 0.55))


def bump_soft():
    return mix((_thud(170, 60, 0.05, 0.2, 2), 0, 0.9), (_boing(330, 0.25, 0.1, 16), 0.008, 0.2))


def ped_oof():
    v = I.vocal([(0, 240), (0.05, 265), (0.24, 150)], [(0, "o"), (0.14, "u")], 0.26, seed=1)
    v = [a * e for a, e in zip(v, env([(0, 0), (0.012, 1), (0.16, 0.8), (0.26, 0)], len(v)))]
    n = ns(0.12)
    puff = [a * e for a, e in zip(svf(noise(n, 4), 2400, 0.8, "bpn"), env([(0, 0), (0.02, 1), (0.12, 0)], n))]
    return mix((v, 0, 1.0), (puff, 0.2, 0.25))


def ped_hey():
    v = I.vocal([(0, 205), (0.06, 230), (0.3, 430)], [(0, "ae"), (0.15, "e"), (0.3, "i")], 0.32, seed=2)
    v = [a * e for a, e in zip(v, env([(0, 0), (0.02, 1), (0.25, 0.9), (0.32, 0)], len(v)))]
    n = ns(0.07)
    h = [a * e for a, e in zip(svf(noise(n, 5), 1800, 0.9, "bpn"), env([(0, 0), (0.03, 1), (0.07, 0.3)], n))]
    return mix((h, 0, 0.25), (v, 0.045, 1.0))


def ped_yay():
    f0 = [(0, 330), (0.12, 450), (0.28, 560), (0.32, 600), (0.36, 545), (0.40, 590), (0.44, 540), (0.48, 520)]
    v = I.vocal(f0, [(0, "ae"), (0.18, "a"), (0.34, "e"), (0.48, "i")], 0.48, seed=3)
    return [a * e for a, e in zip(v, env([(0, 0), (0.02, 1), (0.36, 0.9), (0.48, 0)], len(v)))]


# ------------------------------------------------------------------ driving

def boost():
    dur = 0.95
    n = ns(dur)
    fc = env([(0, 350.0), (0.45, 3600.0), (dur, 2000.0)], n, "exp")
    wh = svf(noise(n, 8), fc, 1.4, "bpn")
    wh = [v * e for v, e in zip(wh, env([(0, 0), (0.22, 1), (0.5, 0.7), (dur, 0)], n))]
    rise = _tone("tri", [(0, 380), (0.32, 1500)], 0.4, [(0, 0), (0.05, 1), (0.25, 0.7), (0.4, 0)], nh=6)
    pop = _thud(220, 90, 0.04, 0.12, 3)
    sp = _sparkles(dur, 12, 0.15, 0.75, 3200, 7500, 9, 0.5)
    return mix((pop, 0, 0.5), (wh, 0, 0.9), (rise, 0.02, 0.35), (sp, 0, 0.6), n=n)


def drift_charge():
    tick = [_sin(p) * e for p, e in zip(phase(3200.0, ns(0.02)), decay(ns(0.02), 0.003))]
    chirp = _tone("tri", [(0, 1200), (0.12, 2400)], 0.16, [(0, 0), (0.005, 1), (0.08, 0.6), (0.16, 0)], nh=5)
    ping = _tone("sine", 4700, 0.15, [(0, 0), (0.002, 1), (0.15, 0)])
    return mix((tick, 0, 0.5), (chirp, 0.01, 0.6), (ping, 0.1, 0.25), n=ns(0.3))


def battery_low():
    def beep(f):
        n = ns(0.13)
        x = [_sin(p) + 0.12 * _sin(3 * p) for p in phase(f, n)]
        return [v * e for v, e in zip(x, env([(0, 0), (0.012, 1), (0.09, 0.8), (0.13, 0)], n))]
    return mix((beep(880), 0, 0.8), (beep(740), 0.21, 0.8), n=ns(0.5))


def battery_swap():
    out = [0.0] * ns(1.45)
    # whirr
    d = 0.55
    n = ns(d)
    f = env([(0, 90), (0.4, 320), (d, 300)], n, "exp")
    m = osc("saw", f, n, nh=24)
    flutter = [0.8 + 0.2 * _sin(TAU * 31 * i / SR) for i in range(n)]
    m = [a * b + 0.15 * c for a, b, c in zip(m, flutter, noise(n, 3))]
    m = biquad(m, "lp", 2200, 0.9)
    m = [v * e for v, e in zip(m, env([(0, 0), (0.08, 0.8), (0.42, 1), (d, 0)], n))]
    mix_into(out, m, 0, 0.45)
    # ka-chunk
    mix_into(out, I.rim(1.0), ns(0.56), 0.6)
    mix_into(out, _thud(160, 60, 0.05, 0.15, 7), ns(0.57), 0.6)
    mix_into(out, I.rim(0.8), ns(0.65), 0.5)
    # power-up chirp
    for k, mm in enumerate((84, 88, 91, 96)):
        t = 0.78 + 0.06 * k
        nd = 0.08 if k < 3 else 0.35
        s = _tone("square", mtof(mm), nd, [(0, 0), (0.004, 1), (nd * 0.5, 0.6), (nd, 0)], nh=6, bright=0.8)
        mix_into(out, lp1(s, 5000), ns(t), 0.3)
    mix_into(out, I.glock(96, 0.5, 0.7), ns(0.96), 0.3)
    return out


def bridge_creak():
    dur = 3.0
    n = ns(dur)
    rnd = random.Random(11)
    # stick-slip creak: jittered impulse train, rate slowly varying
    rate = env([(0, 28), (0.5, 55), (0.9, 35), (1.4, 62), (1.9, 30), (2.4, 48), (dur, 26)], n, "exp")
    imp = [0.0] * n
    ph = 0.0
    for i in range(n):
        ph += rate[i] / SR
        if ph >= 1.0:
            ph -= 1.0 + rnd.uniform(-0.15, 0.15)
            imp[i] = rnd.uniform(0.6, 1.0)
    cr = add(add(scale(svf(imp, 430, 14, "bp"), 1.0), scale(svf(imp, 1020, 12, "bp"), 0.7)),
             scale(svf(imp, 1700, 10, "bp"), 0.4))
    swell = env([(0, 0), (0.15, 1), (0.8, 0.4), (1.1, 1), (1.7, 0.35), (2.0, 0.9), (2.6, 0.3), (dur, 0)], n)
    cr = [v * s for v, s in zip(cr, swell)]
    # motor groan
    wob = [1 + 0.01 * _sin(TAU * 0.9 * i / SR) for i in range(n)]
    g = osc("saw", [55 * w for w in wob], n, nh=30)
    g2 = osc("saw", [82.7 * w for w in wob], n, nh=20)
    gr = biquad([a + 0.5 * b for a, b in zip(g, g2)], "lp", 420, 1.2)
    gr = [v * e for v, e in zip(gr, env([(0, 0), (0.35, 1), (dur - 0.5, 1), (dur, 0)], n))]
    rat = biquad(crackle(n, 90, 4), "hp", 1500)
    rat = [v * e for v, e in zip(rat, env([(0, 0), (0.4, 1), (dur - 0.4, 1), (dur, 0)], n))]
    pk = max(abs(v) for v in cr) or 1.0
    return [0.8 * a / pk + 0.35 * b + 0.15 * c for a, b, c in zip(cr, gr, rat)]


def splash():
    dur = 1.2
    n = ns(dur)
    fc = env([(0, 2600.0), (0.35, 600.0), (dur, 400.0)], n, "exp")
    burst = svf(noise(n, 12), fc, 0.8, "bpn")
    burst = [v * e for v, e in zip(burst, perc(dur, 0.005, 0.24))]
    hiss = [v * e for v, e in zip(biquad(noise(n, 13), "hp", 3500), perc(dur, 0.01, 0.22))]
    plunk = _thud(170, 70, 0.07, 0.25, 14)
    out = mix((burst, 0, 1.0), (hiss, 0, 0.35), (plunk, 0, 0.5), n=n)
    rnd = random.Random(15)
    for k in range(11):
        t = rnd.uniform(0.08, 0.85)
        f0 = rnd.uniform(900, 2200)
        m = ns(0.04)
        fr = env([(0, f0), (0.025, f0 * 1.7), (0.04, f0 * 1.8)], m, "exp")
        b = [_sin(p) * e for p, e in zip(phase(fr, m), decay(m, 0.012))]
        mix_into(out, fade(b, 0.001, 0.005), ns(t), 0.25 * (1.1 - t))
    pk = max(abs(v) for v in out)
    return softclip([v / pk for v in out], 2.5)  # denser body vs. the initial transient


# ------------------------------------------------------------------ UI

def ui_click():
    n = ns(0.035)
    a = [_sin(p) * e for p, e in zip(phase(2200.0, n), decay(n, 0.004))]
    b = [_sin(p) * e for p, e in zip(phase(1100.0, n), decay(n, 0.007))]
    c = [v * e for v, e in zip(biquad(noise(n, 2), "hp", 5000), decay(n, 0.0008))]
    return [0.6 * x + 0.5 * y + 0.3 * z for x, y, z in zip(a, b, c)]


def ui_open():
    a = _tone("sine", [(0, 420), (0.09, 980), (0.14, 1000)], 0.14, [(0, 0), (0.006, 1), (0.08, 0.7), (0.14, 0)])
    b = _tone("sine", 1320, 0.1, [(0, 0), (0.003, 1), (0.1, 0)])
    return mix((a, 0, 0.8), (b, 0.07, 0.3))


def ui_close():
    a = _tone("sine", [(0, 950), (0.09, 420), (0.13, 400)], 0.13, [(0, 0), (0.006, 1), (0.08, 0.7), (0.13, 0)])
    b = _tone("sine", 700, 0.06, [(0, 0), (0.003, 1), (0.06, 0)])
    return mix((b, 0, 0.25), (a, 0.01, 0.8))


def ui_coin():
    n1, n2 = ns(0.07), ns(0.38)
    a = osc("square", 987.77, n1, nh=7, bright=0.85)
    b = osc("square", 1318.5, n2, nh=7, bright=0.85)
    a = [v * e for v, e in zip(a, env([(0, 0), (0.002, 1), (0.07, 0.9)], n1))]
    b = [v * e for v, e in zip(b, perc(0.38, 0.001, 0.11))]
    return lp1(a + b, 7000)


# ------------------------------------------------------------------ stingers

def _brass_chord(notes, gate, vel=0.85):
    out = None
    for m in notes:
        s = I.brass(m, gate, vel)
        out = s if out is None else add(out, s)
    return out


def rank_up():
    out = [0.0] * ns(2.6)
    lead = ((0.0, 72, 0.12), (0.14, 77, 0.12), (0.28, 81, 0.12), (0.42, 84, 0.38),
            (0.86, 81, 0.12), (1.02, 84, 1.15))
    for t, m, d in lead:
        mix_into(out, I.brass(m, d, 0.95), ns(t), 0.45)
    mix_into(out, _brass_chord((72, 77), 0.38, 0.75), ns(0.42), 0.25)
    mix_into(out, _brass_chord((65, 69, 72, 77), 1.15, 0.75), ns(1.02), 0.22)
    for t in (0.42, 1.02):
        mix_into(out, I.tom(1.0, 87.0), ns(t), 0.8)
    for k in range(6):
        mix_into(out, I.tom(0.3 + 0.08 * k, 87.0), ns(0.74 + 0.045 * k), 0.6)
    mix_into(out, I.crash(1.0, seed=3, dur=1.5), ns(1.02), 0.25)
    for k, m in enumerate((89, 93, 96, 101)):
        mix_into(out, I.glock(m, 0.9, 0.8), ns(1.08 + 0.07 * k), 0.25)
    mix_into(out, _sparkles(2.6, 10, 1.1, 2.0, 4000, 8000, 21, 0.25), 0, 1.0)
    return _with_reverb(out, 0.25, 0.8, 0.4, 0.6)[:ns(2.6)]


def rush_start():
    out = [0.0] * ns(2.1)
    for t in (0.0, 0.26):
        w = _tone("square", [(0, 520), (0.2, 1150), (0.23, 1100)], 0.23,
                  [(0, 0), (0.01, 1), (0.18, 0.9), (0.23, 0)], nh=10, bright=0.8)
        mix_into(out, lp1(w, 3500), ns(t), 0.32)
    mix_into(out, _brass_chord((70, 74, 77), 0.12), ns(0.58), 0.25)
    mix_into(out, _brass_chord((72, 76, 79), 0.12), ns(0.74), 0.25)
    mix_into(out, _brass_chord((77, 81, 84, 89), 0.75), ns(0.92), 0.22)
    for t, v in ((0.58, 0.8), (0.74, 0.85), (0.92, 1.0)):
        mix_into(out, I.kick(v), ns(t), 0.7)
        mix_into(out, I.snare(v, seed=int(t * 100)), ns(t), 0.3)
    mix_into(out, I.crash(1.0, seed=4, dur=1.2), ns(0.92), 0.3)
    mix_into(out, _sparkles(2.1, 10, 0.95, 1.6, 4000, 8000, 31, 0.25), 0, 1.0)
    return _with_reverb(out, 0.2, 0.75, 0.4, 0.5)[:ns(2.1)]
