#!/usr/bin/env python3
"""QA for the encoded files: decodes assets/audio/*.ogg with ffmpeg and prints

  peak / RMS (dBFS), short-term (400 ms) RMS percentiles p10/p50/p95,
  clipped samples, and for loops the seam step |last - first| compared with
  the largest sample step within +-2 ms of the seam (<= ~1 means the seam is
  indistinguishable from its surroundings, i.e. no click).

usage: python3 tools/audio/analyze.py [name ...]
"""

import array
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.abspath(os.path.join(HERE, "..", "..", "assets", "audio"))
LOOPS = {"scooter_motor", "drift_loop", "bridge_bell_loop", "ambience_city", "ambience_night",
         "music_main", "music_rush", "music_night", "music_title", "street_organ", "food_sizzle"}


def decode(path):
    info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                           "stream=channels,sample_rate", "-of", "csv=p=0", path],
                          capture_output=True, text=True, check=True).stdout.strip().split(",")
    sr, ch = int(info[0]), int(info[1])
    gran = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                           "stream=duration_ts", "-of", "csv=p=0", path],
                          capture_output=True, text=True).stdout.strip()
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-acodec", "pcm_s16le", "-"],
                         capture_output=True, check=True).stdout
    a = array.array("h")
    a.frombytes(raw)
    chans = [[v / 32768.0 for v in a[c::ch]] for c in range(ch)]
    if gran.isdigit() and int(gran) != len(chans[0]):
        # ffmpeg's ogg demuxer trims 128 samples off single-page streams even
        # though the granule (true length) is right; seam stats are then off.
        print(f"  note: {os.path.basename(path)} decodes to {len(chans[0])} samples, granule says {gran}")
    return sr, chans


def db(x):
    return 20 * math.log10(x) if x > 1e-9 else -180.0


def analyse(name):
    sr, chans = decode(os.path.join(AUDIO, name + ".ogg"))
    n = len(chans[0])
    pk = max(max(abs(v) for v in c) for c in chans)
    rms = math.sqrt(sum(sum(v * v for v in c) for c in chans) / (n * len(chans)))
    w = int(0.4 * sr)
    st = []
    for s in range(0, max(1, n - w + 1), w // 2):
        e = sum(sum(v * v for v in c[s:s + w]) for c in chans) / (w * len(chans))
        st.append(db(math.sqrt(e)))
    st.sort()
    pct = lambda p: st[min(len(st) - 1, int(p * len(st)))]
    clips = sum(1 for c in chans for v in c if abs(v) >= 0.999)
    seam = ratio = None
    if name in LOOPS:
        seam = max(abs(c[0] - c[-1]) for c in chans)
        steps = sorted(abs(c[i + 1] - c[i]) for c in chans for i in range(0, n - 1, 13))
        # compare against the largest step within +-2 ms of the seam: a click
        # would make the seam step stand out from its neighbourhood (> ~1.5)
        w2 = int(0.002 * sr)
        local = max(abs(c[i + 1] - c[i]) for c in chans for i in list(range(n - 1 - w2, n - 1)) + list(range(0, w2)))
        ratio = seam / (local or 1e-9)
    return dict(name=name, dur=n / sr, ch=len(chans), peak=db(pk), rms=db(rms),
                p10=pct(0.10), p50=pct(0.5), p95=pct(0.95), clips=clips, seam=seam, ratio=ratio)


def main():
    names = sys.argv[1:] or sorted(f[:-4] for f in os.listdir(AUDIO) if f.endswith(".ogg"))
    print(f"{'name':18s} {'ch':>2s} {'dur':>6s} {'peak':>6s} {'rms':>6s} {'st p10':>7s} {'st p50':>7s} "
          f"{'st p95':>7s} {'clip':>4s} {'seam':>7s} {'seam/loc':>8s}")
    for nm in names:
        r = analyse(nm)
        seam = f"{r['seam']:7.4f} {r['ratio']:8.2f}" if r["seam"] is not None else f"{'-':>7s} {'-':>8s}"
        print(f"{nm:18s} {r['ch']:2d} {r['dur']:6.2f} {r['peak']:6.1f} {r['rms']:6.1f} {r['p10']:7.1f} "
              f"{r['p50']:7.1f} {r['p95']:7.1f} {r['clips']:4d} {seam}")


if __name__ == "__main__":
    main()
