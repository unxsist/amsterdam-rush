"""loops.py - seamless SFX loops and stereo ambiences.

Seamless strategies used here:
* tonal parts use frequencies that are integer multiples of 1/loop_length,
  so they are exactly periodic;
* noise parts are rendered past the loop end and crossfaded into the start
  (synth.loop_xfade);
* discrete events (bell strikes, birds, crickets, water laps) are mixed into a
  buffer longer than the loop and folded back (synth.fold), so tails that
  ring past the loop end continue at the start.
"""

import math
import random

import instruments as I
import sfx
from synth import (SR, TAU, _sin, add, biquad, decay, env, fade, fold, lp1,
                   loop_xfade, mix_into, noise, ns, phase, reverb, rms, scale,
                   svf)


def _t(n, off=0):
    k = TAU / SR
    return [k * (i + off) for i in range(n)]  # radians per Hz


# ------------------------------------------------------------------ scooter

def scooter_motor():
    """2.0 s loop. All periodic components are multiples of 0.5 Hz."""
    L, P, X = ns(2.0), ns(0.1), ns(0.25)
    n = P + L + X
    w = _t(n)
    hum = [_sin(110 * a + 0.15 * _sin(5 * a)) for a in w]
    hum2 = [0.35 * _sin(220 * a + 0.3 * _sin(5 * a)) + 0.12 * _sin(330 * a) for a in w]
    whine = [_sin(660 * a + 0.6 * _sin(5 * a + 1.0)) + 0.2 * _sin(1320 * a + 1.2 * _sin(5 * a + 1.0))
             for a in w]
    whine2 = [_sin(990 * a + 0.5) for a in w]
    trem = [1.0 + 0.06 * _sin(7.5 * a) + 0.04 * _sin(0.5 * a) for a in w]
    nz = lp1(noise(n, 1), 900)
    k = 1.0 / (rms(nz) or 1.0)
    nz = [v * k * (1.0 + 0.3 * _sin(15 * a)) for v, a in zip(nz, w)]
    x = [(0.55 * a + 0.55 * b + 0.15 * c + 0.05 * d) * t + 0.035 * e
         for a, b, c, d, t, e in zip(hum, hum2, whine, whine2, trem, nz)]
    x = biquad(x, "lp", 2600, 0.7)
    return loop_xfade(x[P:], L, X, power=False)


def drift_loop():
    """1.5 s loop. Periodic parts are multiples of 2/3 Hz."""
    L, P, X = ns(1.5), ns(0.1), ns(0.3)
    n = P + L + X
    w = _t(n)
    ph = [1300 * a + 6.0 * _sin(6 * a) + 2.0 * _sin(10 * a + 0.5) for a in w]
    tone = [_sin(p) + 0.3 * _sin(2 * p) + 0.1 * _sin(3 * p) for p in ph]
    chat = [0.75 + 0.25 * _sin(13.333333333333334 * a) for a in w]
    n1 = svf(noise(n, 2), 1900, 2.0, "bpn")
    n2 = svf(noise(n, 3), 500, 0.8, "bpn")
    r1, r2 = rms(n1) or 1, rms(n2) or 1
    x = [0.3 * t * c + 0.22 * a / r1 * c + 0.18 * b / r2 for t, c, a, b in zip(tone, chat, n1, n2)]
    x = lp1(x, 6000)
    return loop_xfade(x[P:], L, X, power=False)


def bridge_bell_loop():
    """1.0 s loop: two strikes ('ding-ding-ding...'), tails folded.

    Strikes sit at 0.25 / 0.75 s so no transient lands on the loop seam."""
    L = ns(1.0)
    buf = [0.0] * (L + ns(1.5))
    for k, t in enumerate((0.25, 0.75)):
        mix_into(buf, sfx._bridge_strike(seed=k), ns(t), 1.0 if k == 0 else 0.93)
    return fold(buf, L)


# ------------------------------------------------------------------ ambiences

def _bed(L, X, fc, seed, mod_hz, mod_depth, phase0):
    n = L + X
    w = _t(n)
    b = lp1(lp1(noise(n, seed), fc), fc * 2)
    k = 1.0 / (rms(b) or 1.0)
    return [v * k * (1.0 + mod_depth * _sin(mod_hz * a + phase0)) for v, a in zip(b, w)]


def _place_st(bufs, sig, t, p, g):
    a = (p + 1.0) * math.pi / 4.0
    i = ns(t) % (len(bufs[0]) - ns(3.0)) if t >= 0 else 0
    mix_into(bufs[0], sig, i, g * math.cos(a))
    mix_into(bufs[1], sig, i, g * math.sin(a))


def _water(bufs, rnd, L_s, density, gain, pan_c):
    t = rnd.uniform(0, 0.5)
    while t < L_s:
        d = rnd.uniform(0.35, 0.6)
        m = ns(d)
        fc = rnd.uniform(250, 650)
        s = svf(noise(m, rnd.randrange(10 ** 6)), fc, 1.3, "bpn")
        s = [v * e for v, e in zip(s, env([(0, 0), (d * 0.25, 1), (d, 0)], m))]
        _place_st(bufs, s, t, pan_c + rnd.uniform(-0.25, 0.25), gain * rnd.uniform(0.5, 1.0))
        if rnd.random() < 0.18:  # little blub
            mm = ns(0.06)
            f0 = rnd.uniform(280, 420)
            b = [_sin(p) * e for p, e in zip(phase(env([(0, f0), (0.06, f0 * 1.5)], mm, "exp"), mm),
                                             decay(mm, 0.02))]
            _place_st(bufs, fade(b, 0.002, 0.01), t + 0.1, pan_c, gain * 0.35)
        t += rnd.uniform(0.6, 1.6) / density


def _chirp(f0, f1, d, h2=0.15):
    m = ns(d)
    fr = env([(0, f0), (d, f1)], m, "exp")
    x = [_sin(p) + h2 * _sin(2 * p) for p in phase(fr, m)]
    e = [math.sin(math.pi * i / m) ** 2 for i in range(m)]
    return [a * b for a, b in zip(x, e)]


def _bird(rnd):
    kind = rnd.choice("ABCA")
    out = [0.0] * ns(1.6)
    if kind == "A":  # tweet tweet
        f = rnd.uniform(2600, 3200)
        for k in range(rnd.randint(2, 4)):
            mix_into(out, _chirp(f, f * 1.5, 0.07), ns(k * 0.12), 1.0 - 0.1 * k)
    elif kind == "B":  # trill
        f = rnd.uniform(3300, 3800)
        for k in range(rnd.randint(6, 10)):
            ff = f if k % 2 == 0 else f * 1.12
            mix_into(out, _chirp(ff, ff * 1.05, 0.035), ns(k * 0.045), 0.8)
    else:  # whistle-dee
        f = rnd.uniform(2400, 2800)
        mix_into(out, _chirp(f, f * 1.3, 0.15, 0.05), 0, 0.9)
        mix_into(out, _chirp(f * 1.3, f * 1.15, 0.16, 0.05), ns(0.17), 0.8)
    return out


def _cricket_pulse(fc):
    m = ns(0.013)
    return [_sin(p) * math.sin(math.pi * i / m) ** 2 for i, p in enumerate(phase(fc, m))]


def _cricket(bufs, rnd, L_s, fc, period, pulses, pan, gain):
    pulse = _cricket_pulse(fc)
    t = rnd.uniform(0, period)
    while t < L_s:
        if rnd.random() < 0.12:  # pause
            t += period * rnd.randint(2, 5)
            continue
        a = gain * rnd.uniform(0.7, 1.0)
        for k in range(pulses):
            _place_st(bufs, pulse, t + k * 0.022, pan, a * (0.8 + 0.2 * (k % 2)))
        t += period * rnd.uniform(0.92, 1.08)


def _ambience(L_s, seed, bed_fc, bed_gain, air_gain, events_fn, rev_wet, room):
    L, X, T = ns(L_s), ns(1.0), ns(3.0)
    rnd = random.Random(seed)
    # beds (crossfaded noise)
    out = []
    for ch in range(2):
        b = _bed(L, X, bed_fc, seed * 10 + ch, 0.1, 0.25, ch * 2.0)
        air = svf(noise(L + X, seed * 10 + ch + 5), 2600, 0.5, "bpn")
        ka = 1.0 / (rms(air) or 1.0)
        w = _t(L + X)
        air = [v * ka * (0.7 + 0.3 * _sin(a * (1 / 7.5) + ch)) for v, a in zip(air, w)]
        x = [bed_gain * p + air_gain * q for p, q in zip(b, air)]
        out.append(loop_xfade(x, L, X, power=True))
    # events (folded)
    ev = ([0.0] * (L + T), [0.0] * (L + T))
    events_fn(ev, rnd, L_s)
    wl, wr = reverb([(a + b) * 0.5 for a, b in zip(*ev)], room=room, damp=0.5, tail=0.0)
    evl = [a + rev_wet * b for a, b in zip(ev[0], wl)]
    evr = [a + rev_wet * b for a, b in zip(ev[1], wr)]
    evl, evr = fold(evl, L), fold(evr, L)
    return add(out[0], evl), add(out[1], evr)


def ambience_city():
    def events(ev, rnd, L_s):
        _water(ev, rnd, L_s, 1.0, 0.35, -0.35)
        t = rnd.uniform(0.5, 2.0)
        while t < L_s:
            _place_st(ev, _bird(rnd), t, rnd.uniform(-0.75, 0.75), rnd.uniform(0.05, 0.11))
            t += rnd.uniform(2.2, 5.5)
        bell = lp1(sfx.bike_bell(), 2500)
        for t, p in ((9.5, 0.55), (23.2, -0.5)):
            _place_st(ev, bell, t, p, 0.05)
    return _ambience(30.0, 7, 380, 0.005, 0.002, events, 0.45, 0.8)


def ambience_night():
    def events(ev, rnd, L_s):
        _water(ev, rnd, L_s, 0.7, 0.20, -0.3)
        _cricket(ev, rnd, L_s, 4600, 0.62, 3, -0.6, 0.05)
        _cricket(ev, rnd, L_s, 4950, 0.81, 4, 0.55, 0.04)
        _cricket(ev, rnd, L_s, 4300, 0.55, 3, 0.1, 0.025)
        for k in range(4):  # distant chorus
            _cricket(ev, rnd, L_s, rnd.uniform(4000, 5200), rnd.uniform(0.45, 0.9), rnd.randint(2, 4),
                     rnd.uniform(-0.9, 0.9), 0.012)
    return _ambience(30.0, 9, 260, 0.004, 0.001, events, 0.6, 0.86)
