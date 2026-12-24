"""synth.py - a tiny pure-Python (stdlib only) synthesis toolkit.

Conventions
-----------
* Sample rate is SR (44100 Hz).
* A mono signal is a plain ``list`` of floats in roughly [-1, 1].
* A stereo signal is a tuple ``(left, right)`` of two equal-length lists.
* Everything is written with list comprehensions / itertools so the inner
  loops run in C as much as possible. Only recursive filters use explicit
  per-sample Python loops; long recursive delays (echo, reverb) are processed
  in blocks of the delay length, which vectorises them too.
"""

import array
import math
import operator
import random
import wave
from itertools import accumulate, repeat

SR = 44100
TAU = 2.0 * math.pi
_sin = math.sin
_exp = math.exp


# ---------------------------------------------------------------- basics

def ns(sec):
    """Seconds -> sample count."""
    return max(0, int(round(sec * SR)))


def mtof(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


def db(x):
    """dB -> linear gain."""
    return 10.0 ** (x / 20.0)


def to_db(x):
    return 20.0 * math.log10(x) if x > 1e-12 else -240.0


def zeros(n):
    return [0.0] * n


def scale(x, g):
    return [v * g for v in x]


def mul(a, b):
    return [p * q for p, q in zip(a, b)]


def add(a, b):
    """Sum of two signals; result has the longer length."""
    if len(a) < len(b):
        a, b = b, a
    out = list(a)
    out[:len(b)] = [p + q for p, q in zip(a, b)]
    return out


def mix_into(buf, src, offset=0, gain=1.0):
    """buf[offset:] += gain*src (in place, clipped to buf length)."""
    if offset < 0:
        src = src[-offset:]
        offset = 0
    end = min(len(buf), offset + len(src))
    if end <= offset:
        return buf
    if gain == 1.0:
        buf[offset:end] = [a + b for a, b in zip(buf[offset:end], src)]
    else:
        buf[offset:end] = [a + gain * b for a, b in zip(buf[offset:end], src)]
    return buf


def mix(*items, n=None):
    """mix((sig, offset_sec, gain), ...) -> new buffer."""
    if n is None:
        n = max(ns(o) + len(s) for s, o, g in items)
    buf = zeros(n)
    for s, o, g in items:
        mix_into(buf, s, ns(o), g)
    return buf


def pad(x, n):
    return x[:n] + [0.0] * max(0, n - len(x))


def shift(x, n):
    """Delay by n samples (same length)."""
    if n <= 0:
        return list(x)
    return [0.0] * n + x[:-n]


def pan(x, p, gain=1.0):
    """Equal-power pan, p in [-1 (left), 1 (right)] -> (l, r)."""
    a = (p + 1.0) * math.pi / 4.0
    gl, gr = math.cos(a) * gain, math.sin(a) * gain
    return [v * gl for v in x], [v * gr for v in x]


def stereo_add(dst, src, offset=0, gain=1.0):
    mix_into(dst[0], src[0], offset, gain)
    mix_into(dst[1], src[1], offset, gain)
    return dst


# ---------------------------------------------------------------- envelopes

def geom(n, start, ratio):
    """start, start*r, start*r^2, ... (n values)."""
    if n <= 0:
        return []
    return list(accumulate(repeat(ratio, n - 1), operator.mul, initial=start))


def decay(n, tau, start=1.0):
    """Exponential decay with time constant tau seconds."""
    return geom(n, start, _exp(-1.0 / max(1e-6, tau * SR)))


def ramp(n, v0, v1):
    """n samples from v0 towards v1 (end exclusive)."""
    if n <= 0:
        return []
    d = (v1 - v0) / n
    return [v0 + d * k for k in range(n)]


def eramp(n, v0, v1):
    """Geometric ramp (both values > 0), end exclusive."""
    if n <= 0:
        return []
    return geom(n, v0, (v1 / v0) ** (1.0 / n))


def env(points, n=None, curve="lin"):
    """Piecewise envelope from [(t_sec, value), ...].

    curve='lin' linear segments, 'exp' geometric (values must be > 0).
    Padded with the final value up to n samples.
    """
    seg = eramp if curve == "exp" else ramp
    out = []
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        m = ns(t1) - len(out)
        if m > 0:
            out.extend(seg(m, v0, v1))
    if n is None:
        n = ns(points[-1][0])
    if len(out) < n:
        out.extend([points[-1][1]] * (n - len(out)))
    return out[:n]


def adsr(gate, a=0.005, d=0.1, s=0.7, r=0.1, peak=1.0):
    """ADSR envelope, total length = gate + r seconds.

    Attack linear, decay exponential towards s, release exponential with a
    linear taper so it lands exactly on 0.
    """
    ng, nr = ns(gate), max(1, ns(r))
    na = min(ns(a), ng) if ng > 0 else 0
    out = ramp(na, 0.0, peak)
    nd = max(0, ng - na)
    k = _exp(-3.0 / max(1, ns(d)))
    out += [s + (peak - s) * v for v in geom(nd, 1.0, k)]
    last = out[-1] if out else 0.0
    rel = geom(nr, last, _exp(-4.0 / nr))
    out += [v * (1.0 - i / nr) for i, v in enumerate(rel)]
    return out


def perc(dur, a=0.002, tau=0.2):
    """Percussive envelope: linear attack, exponential decay, tapered end."""
    n = ns(dur)
    na = min(ns(a), n)
    out = ramp(na, 0.0, 1.0) + decay(n - na, tau)
    return fade(out, 0.0, min(0.02, dur * 0.2))


def fade(x, fin=0.002, fout=0.01):
    """Raised-cosine fade in / fade out (returns new list)."""
    x = list(x)
    n = len(x)
    a = min(ns(fin), n)
    b = min(ns(fout), n)
    for i in range(a):
        x[i] *= 0.5 - 0.5 * math.cos(math.pi * i / a)
    for i in range(b):
        x[n - 1 - i] *= 0.5 - 0.5 * math.cos(math.pi * i / b)
    return x


# ---------------------------------------------------------------- oscillators

def phase(freq, n, ph0=0.0):
    """Running phase (radians) for a constant or per-sample frequency."""
    if isinstance(freq, (int, float)):
        inc = TAU * freq / SR
        return [ph0 + inc * i for i in range(n)]
    k = TAU / SR
    return list(accumulate((f * k for f in freq[:n - 1]), initial=ph0))


def sine(freq, n, ph0=0.0):
    return [_sin(p) for p in phase(freq, n, ph0)]


def additive(ph, parts):
    """Sum of partials over a phase list: parts = [(ratio, amp), ...]."""
    out = None
    for r, a in parts:
        if a == 0.0:
            continue
        if out is None:
            out = [a * _sin(r * p) for p in ph]
        else:
            out = [o + a * _sin(r * p) for o, p in zip(out, ph)]
    return out if out is not None else [0.0] * len(ph)


def shape_parts(kind, f0, nh=16, fmax=16000.0, bright=1.0):
    """Band-limited partial lists for classic waveforms."""
    lim = max(1, int(fmax / max(f0, 1.0)))
    parts = []
    for k in range(1, min(nh, lim) + 1):
        if kind == "saw":
            a = 1.0 / k
        elif kind == "square":
            a = 1.0 / k if k % 2 else 0.0
        elif kind == "tri":
            a = (1.0 / (k * k)) * (1 if (k // 2) % 2 == 0 else -1) if k % 2 else 0.0
        elif kind == "pulse25":
            a = abs(math.sin(math.pi * k * 0.25)) / k
        else:
            raise ValueError(kind)
        if a:
            parts.append((k, a * bright ** (k - 1)))
    return parts


def osc(kind, freq, n, nh=16, ph0=0.0, bright=1.0):
    """Band-limited saw / square / tri / pulse25 (additive)."""
    if kind == "sine":
        return sine(freq, n, ph0)
    fpk = freq if isinstance(freq, (int, float)) else max(freq[:n])
    return additive(phase(freq, n, ph0), shape_parts(kind, fpk, nh, bright=bright))


TBL = 4096
_TMASK = TBL - 1


def make_table(parts):
    """Single-cycle wavetable from [(harmonic, amp), ...]."""
    return [sum(a * _sin(TAU * h * i / TBL) for h, a in parts) for i in range(TBL)]


def wt(table, freq, n, ph0=0.0):
    """Wavetable oscillator (constant frequency, no interpolation)."""
    inc = TBL * freq / SR
    t = table
    return [t[int(ph0 + inc * i) & _TMASK] for i in range(n)]


def fm(fc, n, ratio, index, ph0=0.0):
    """2-operator phase modulation: sin(pc + I*sin(ratio*pc))."""
    ph = phase(fc, n, ph0)
    if isinstance(index, (int, float)):
        return [_sin(p + index * _sin(ratio * p)) for p in ph]
    return [_sin(p + I * _sin(ratio * p)) for p, I in zip(ph, index)]


def noise(n, seed=0):
    r = random.Random(seed).random
    return [2.0 * r() - 1.0 for _ in range(n)]


def crackle(n, density, seed=0):
    """Sparse random impulses (density = impulses per second)."""
    rnd = random.Random(seed)
    out = [0.0] * n
    p = density / SR
    for i in range(n):
        if rnd.random() < p:
            out[i] = rnd.uniform(-1, 1)
    return out


# ---------------------------------------------------------------- filters

def lp1(x, fc):
    a = 1.0 - _exp(-TAU * fc / SR)
    y = 0.0
    out = [0.0] * len(x)
    for i, v in enumerate(x):
        y += a * (v - y)
        out[i] = y
    return out


def hp1(x, fc):
    return [a - b for a, b in zip(x, lp1(x, fc))]


def biquad(x, kind, fc, q=0.7071, gain_db=0.0):
    """RBJ cookbook biquad, constant coefficients.

    kind: lp, hp, bp (0 dB peak), peak, lowshelf, highshelf, notch
    """
    w = TAU * min(fc, SR * 0.49) / SR
    cw, sw = math.cos(w), math.sin(w)
    al = sw / (2.0 * q)
    A = 10.0 ** (gain_db / 40.0)
    if kind == "lp":
        b0, b1, b2 = (1 - cw) / 2, 1 - cw, (1 - cw) / 2
        a0, a1, a2 = 1 + al, -2 * cw, 1 - al
    elif kind == "hp":
        b0, b1, b2 = (1 + cw) / 2, -(1 + cw), (1 + cw) / 2
        a0, a1, a2 = 1 + al, -2 * cw, 1 - al
    elif kind == "bp":
        b0, b1, b2 = al, 0.0, -al
        a0, a1, a2 = 1 + al, -2 * cw, 1 - al
    elif kind == "notch":
        b0, b1, b2 = 1.0, -2 * cw, 1.0
        a0, a1, a2 = 1 + al, -2 * cw, 1 - al
    elif kind == "peak":
        b0, b1, b2 = 1 + al * A, -2 * cw, 1 - al * A
        a0, a1, a2 = 1 + al / A, -2 * cw, 1 - al / A
    elif kind in ("lowshelf", "highshelf"):
        sq = 2 * math.sqrt(A) * al
        if kind == "lowshelf":
            b0 = A * ((A + 1) - (A - 1) * cw + sq)
            b1 = 2 * A * ((A - 1) - (A + 1) * cw)
            b2 = A * ((A + 1) - (A - 1) * cw - sq)
            a0 = (A + 1) + (A - 1) * cw + sq
            a1 = -2 * ((A - 1) + (A + 1) * cw)
            a2 = (A + 1) + (A - 1) * cw - sq
        else:
            b0 = A * ((A + 1) + (A - 1) * cw + sq)
            b1 = -2 * A * ((A - 1) + (A + 1) * cw)
            b2 = A * ((A + 1) + (A - 1) * cw - sq)
            a0 = (A + 1) - (A - 1) * cw + sq
            a1 = 2 * ((A - 1) - (A + 1) * cw)
            a2 = (A + 1) - (A - 1) * cw - sq
    else:
        raise ValueError(kind)
    b0, b1, b2, a1, a2 = b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0
    z1 = z2 = 0.0
    out = [0.0] * len(x)
    for i, v in enumerate(x):
        y = b0 * v + z1
        z1 = b1 * v - a1 * y + z2
        z2 = b2 * v - a2 * y
        out[i] = y
    return out


def svf(x, fc, q=0.7071, mode="lp"):
    """Topology-preserving state-variable filter (stable for any cutoff).

    fc may be a constant or a per-sample list (filter sweeps).
    mode: lp, hp, bp (peak gain = q), bpn (0 dB peak), notch.
    """
    k = 1.0 / q
    ic1 = ic2 = 0.0
    n = len(x)
    out = [0.0] * n
    nyq = SR * 0.45
    const = isinstance(fc, (int, float))
    if const:
        g = math.tan(math.pi * min(fc, nyq) / SR)
        a1 = 1.0 / (1.0 + g * (g + k))
        a2 = g * a1
        a3 = g * a2
    tan = math.tan
    pi_sr = math.pi / SR
    m = {"lp": 0, "bp": 1, "bpn": 2, "hp": 3, "notch": 4}[mode]
    for i in range(n):
        if not const:
            f = fc[i]
            g = tan(pi_sr * (f if f < nyq else nyq))
            a1 = 1.0 / (1.0 + g * (g + k))
            a2 = g * a1
            a3 = g * a2
        v0 = x[i]
        v3 = v0 - ic2
        v1 = a1 * ic1 + a2 * v3
        v2 = ic2 + a2 * ic1 + a3 * v3
        ic1 = 2.0 * v1 - ic1
        ic2 = 2.0 * v2 - ic2
        if m == 0:
            out[i] = v2
        elif m == 1:
            out[i] = v1
        elif m == 2:
            out[i] = k * v1
        elif m == 3:
            out[i] = v0 - k * v1 - v2
        else:
            out[i] = v0 - k * v1
    return out


def bandnoise(n, fc, q=1.0, seed=0):
    return svf(noise(n, seed), fc, q, "bpn")


def softclip(x, drive=1.0):
    """tanh saturation, unity small-signal gain."""
    t = math.tanh
    if drive <= 0:
        return list(x)
    inv = 1.0 / drive
    return [t(v * drive) * inv for v in x]


# ---------------------------------------------------------------- delays / reverb

def feedback_delay(x, D, g, n=None):
    """y[n] = x[n] + g*y[n-D]   (block processed, D >= 1)."""
    if n is None:
        n = len(x)
    xs = x[:n] + [0.0] * max(0, n - len(x))
    y = xs[:D]
    for s in range(D, n, D):
        e = min(s + D, n)
        y.extend([a + g * b for a, b in zip(xs[s:e], y[s - D:e - D])])
    return y


def echo(x, time, fb=0.35, wet=0.3, tail=0.0, damp_fc=3500.0):
    """Feedback echo; returns x + wet*echoes, extended by tail seconds."""
    n = len(x) + ns(tail)
    D = max(1, ns(time))
    w = shift(feedback_delay(x, D, fb, n), D)
    if damp_fc:
        w = lp1(w, damp_fc)
    return add(x, scale(w, wet))


def _comb_damped(x, D, g, damp):
    # y[n] = x[n] + g*((1-damp)*y[n-D] + damp*y[n-D-1])
    P = D + 1
    y = [0.0] * P
    a0, a1 = g * (1.0 - damp), g * damp
    n = len(x)
    for s in range(0, n, D):
        e = min(s + D, n)
        y.extend([xv + a0 * p0 + a1 * p1 for xv, p0, p1 in
                  zip(x[s:e], y[s - D + P:e - D + P], y[s - D - 1 + P:e - D - 1 + P])])
    return y[P:]


def _allpass(x, D, g):
    v = feedback_delay(x, D, g)
    vd = shift(v, D)
    return [b - g * a for a, b in zip(v, vd)]


_COMBS = (1116, 1188, 1277, 1356, 1422, 1491, 1557, 1617)
_APS = (556, 441, 341, 225)


def reverb(x, room=0.82, damp=0.35, tail=2.5, spread=23, predelay=0.012,
           decimate=2, combs=_COMBS):
    """Freeverb-style stereo reverb; returns the WET (l, r) signal only.

    Runs at SR/decimate (reverb tails are dark anyway; halves the cost).
    Output length = len(x) + tail seconds.
    """
    n_out = len(x) + ns(tail)
    d = decimate
    xs = x + [0.0] * (n_out - len(x))
    if d > 1:
        m = n_out // d
        xd = [0.25 * xs[max(0, i * d - 1)] + 0.5 * xs[i * d] + 0.25 * xs[min(n_out - 1, i * d + 1)]
              for i in range(m)]
    else:
        xd = xs
    pre = max(0, ns(predelay) // d)
    if pre:
        xd = shift(xd, pre)
    outs = []
    for side in (0, spread):
        acc = [0.0] * len(xd)
        for c in combs:
            D = max(2, (c + side) // d)
            acc = [a + b for a, b in zip(acc, _comb_damped(xd, D, room, damp))]
        g = 1.0 / len(combs)
        acc = [v * g for v in acc]
        for a in _APS:
            acc = _allpass(acc, max(2, (a + side) // d), 0.5)
        if d > 1:
            up = [0.0] * n_out
            m = len(acc)
            nxt = acc[1:] + [0.0]
            up[0:m * d:d] = acc
            for k in range(1, d):
                fr = k / d
                up[k:m * d:d] = [a + (b - a) * fr for a, b in zip(acc, nxt)]
            acc = up
        outs.append(acc[:n_out])
    return outs[0], outs[1]


# ---------------------------------------------------------------- loops / levels

def fold(x, L):
    """Wrap everything beyond L back onto the start (seamless loop mixing)."""
    out = list(x[:L]) + [0.0] * max(0, L - len(x))
    for s in range(L, len(x), L):
        mix_into(out, x[s:s + L], 0)
    return out


def loop_xfade(x, L, X, power=False):
    """Make x[:L] loop seamlessly by crossfading x[L:L+X] into the start.

    Needs len(x) >= L + X. power=True for uncorrelated material (noise),
    False (linear) when the material is (partly) periodic in L.
    """
    assert len(x) >= L + X, (len(x), L, X)
    out = list(x[:L])
    for i in range(X):
        t = i / X
        if power:
            wi, wo = math.sin(t * math.pi / 2), math.cos(t * math.pi / 2)
        else:
            wi, wo = t, 1.0 - t
        out[i] = x[i] * wi + x[L + i] * wo
    return out


def trim_tail(x, thresh_db=-60.0, keep=0.03):
    """Drop trailing near-silence (relative to the peak), keeping `keep` s."""
    pk = peak(x)
    if pk <= 0:
        return x
    t = pk * db(thresh_db)
    i = len(x) - 1
    while i > 0 and abs(x[i]) < t:
        i -= 1
    return x[:min(len(x), i + 1 + ns(keep))]


def peak(x):
    return max(max(x), -min(x)) if x else 0.0


def rms(x):
    return math.sqrt(sum(v * v for v in x) / len(x)) if x else 0.0


def remove_mean(x):
    m = sum(x) / len(x)
    return [v - m for v in x]


def max_short_rms(chans, win=0.1):
    """Loudest short-term RMS (window win seconds, 50% hop) over all channels."""
    w = max(1, ns(win))
    n = len(chans[0])
    best = 0.0
    for s in range(0, max(1, n - w + 1), w // 2 or 1):
        e = sum(sum(v * v for v in c[s:s + w]) for c in chans) / (w * len(chans))
        best = max(best, e)
    return math.sqrt(best)


def normalize(chans, peak_db):
    """Scale a list of channels so the overall peak hits peak_db dBFS."""
    p = max(peak(c) for c in chans)
    if p <= 0:
        return chans
    g = db(peak_db) / p
    return [[v * g for v in c] for c in chans]


def limiter(chans, ceiling_db=-6.0, release=0.12, block=32, circular=False):
    """Look-ahead block peak limiter (gain never exceeds 1).

    circular=True treats the signal as a loop (gain state wraps around).
    """
    thr = db(ceiling_db)
    n = len(chans[0])
    nb = (n + block - 1) // block
    need = []
    for b in range(nb):
        s, e = b * block, min(n, (b + 1) * block)
        p = max(max(map(abs, c[s:e])) for c in chans)
        need.append(min(1.0, thr / p) if p > 0 else 1.0)
    tgt = [min(need[b], need[(b + 1) % nb] if circular else need[min(b + 1, nb - 1)])
           for b in range(nb)]
    rc = 1.0 - _exp(-block / (release * SR))
    g = 1.0
    gains = [1.0] * nb
    for _ in range(2 if circular else 1):
        for b in range(nb):
            g = min(tgt[b], g + (1.0 - g) * rc)
            gains[b] = g
    # per-sample interpolation: block b ramps from gains[b-1] to gains[b]
    curve = []
    prev = gains[-1] if circular else gains[0]
    for b in range(nb):
        m = min(block, n - b * block)
        gb = gains[b]
        d = (gb - prev) / m
        curve.extend([prev + d * (k + 1) for k in range(m)])
        prev = gb
    return [[v * c for v, c in zip(ch, curve)] for ch in chans]


# ---------------------------------------------------------------- I/O + stats

def write_wav(path, chans):
    nch = len(chans)
    n = len(chans[0])
    ints = []
    for c in chans:
        ints.append(array.array("h", [int(32767.0 * (v if -1.0 < v < 1.0 else (1.0 if v > 0 else -1.0)))
                                      for v in c]))
    if nch == 1:
        data = ints[0]
    else:
        data = array.array("h", bytes(2 * nch * n))
        for k in range(nch):
            data[k::nch] = ints[k]
    with wave.open(path, "wb") as w:
        w.setnchannels(nch)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def stats(chans, loop=False):
    """Peak / RMS dBFS, DC, and loop-seam metrics (worst channel)."""
    pk = max(peak(c) for c in chans)
    r = math.sqrt(sum(rms(c) ** 2 for c in chans) / len(chans))
    dc = max(abs(sum(c) / len(c)) for c in chans)
    seam = slope = step = 0.0
    if loop:
        for c in chans:
            seam = max(seam, abs(c[0] - c[-1]))
            # slope mismatch: step across the seam vs the step just before it
            slope = max(slope, abs((c[0] - c[-1]) - (c[-1] - c[-2])))
            step = max(step, sum(abs(c[i + 1] - c[i]) for i in range(0, len(c) - 1, 7)) /
                       len(range(0, len(c) - 1, 7)))
    return {"peak_db": to_db(pk), "rms_db": to_db(r), "dc": dc,
            "seam": seam, "slope": slope, "avg_step": step,
            "dur": len(chans[0]) / SR}
