#!/usr/bin/env python3
"""Build every game sound: python3 tools/audio/build_audio.py [--only a,b] [--keep-wav] [-j N]

Synthesises each sound (pure Python), post-processes it according to its
class, writes a 16-bit WAV, encodes OGG Vorbis with ffmpeg into
assets/audio/, and prints a QA table (duration, peak, RMS, DC, loop seam).
"""

import argparse
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True  # keep tools/audio free of __pycache__

import loops  # noqa: E402
import music  # noqa: E402
import sfx  # noqa: E402
from synth import (SR, db, fade, hp1, limiter, max_short_rms, normalize,  # noqa: E402
                   remove_mean, stats, trim_tail, write_wav)

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT_DIR = os.path.join(ROOT, "assets", "audio")

# class -> (peak dBFS, loop?)
#   sfx   one-shot, mono, DC-blocked, edge fades, peak -3 dBFS, but the loudest
#         100 ms window is capped at -11 dBFS RMS so pure tones (beeps, horns)
#         don't come out much louder than percussive sounds
#   loop  mono seamless loop, mean removed, peak -3 dBFS (optional RMS cap for
#         continuous beds like the motor)
#   amb   stereo seamless ambience, set to an absolute RMS target (opts["rms"],
#         city -28 / night -31 dBFS) and peak-limited to -9 dBFS
#   music stereo seamless loop, RMS-matched + limited to -6 dBFS inside music.py
CLASSES = {"sfx": (-3.0, False), "loop": (-3.0, True), "amb": (-9.0, True), "music": (-6.0, True)}

SOUNDS = [
    # name, class, function
    ("scooter_motor", "loop", loops.scooter_motor, {"rms_max": -20.0}),
    ("drift_loop", "loop", loops.drift_loop, {"rms_max": -18.0}),
    ("bridge_bell_loop", "loop", loops.bridge_bell_loop),
    ("ambience_city", "amb", loops.ambience_city, {"rms": -28.0}),
    ("ambience_night", "amb", loops.ambience_night, {"rms": -31.0}),
    ("music_main", "music", music.music_main),
    ("music_rush", "music", music.music_rush),
    ("music_night", "music", music.music_night),
    ("horn_meep", "sfx", sfx.horn_meep),
    ("horn_honk", "sfx", sfx.horn_honk),
    ("bike_bell", "sfx", sfx.bike_bell),
    ("tram_bell", "sfx", sfx.tram_bell),
    ("car_horn", "sfx", sfx.car_horn),
    ("pickup", "sfx", sfx.pickup),
    ("deliver", "sfx", sfx.deliver),
    ("five_star", "sfx", sfx.five_star),
    ("order_new", "sfx", sfx.order_new),
    ("order_ready", "sfx", sfx.order_ready),
    ("order_expired", "sfx", sfx.order_expired),
    ("bonk", "sfx", sfx.bonk),
    ("bump_soft", "sfx", sfx.bump_soft),
    ("boost", "sfx", sfx.boost),
    ("drift_charge", "sfx", sfx.drift_charge),
    ("battery_low", "sfx", sfx.battery_low),
    ("battery_swap", "sfx", sfx.battery_swap),
    ("bridge_creak", "sfx", sfx.bridge_creak),
    ("boat_horn", "sfx", sfx.boat_horn),
    ("ped_oof", "sfx", sfx.ped_oof),
    ("ped_hey", "sfx", sfx.ped_hey),
    ("ped_yay", "sfx", sfx.ped_yay),
    ("ui_click", "sfx", sfx.ui_click),
    ("ui_open", "sfx", sfx.ui_open),
    ("ui_close", "sfx", sfx.ui_close),
    ("ui_coin", "sfx", sfx.ui_coin),
    ("rank_up", "sfx", sfx.rank_up),
    ("rush_start", "sfx", sfx.rush_start),
    ("splash", "sfx", sfx.splash),
]


SFX_ST_RMS_MAX = -11.0
SOUNDS = [s if len(s) == 4 else s + ({},) for s in SOUNDS]


def _cap(chans, level_db, measure):
    lvl = measure(chans)
    if lvl > db(level_db):
        g = db(level_db) / lvl
        chans = [[v * g for v in c] for c in chans]
    return chans


def postprocess(sig, cls, opts=None):
    opts = opts or {}
    chans = [sig] if isinstance(sig[0], float) else list(sig)
    peak_db, is_loop = CLASSES[cls]
    if cls == "sfx":
        chans = [fade(trim_tail(hp1(c, 12.0)), 0.001, 0.015) for c in chans]
        chans = normalize(chans, peak_db)
        chans = _cap(chans, opts.get("st_rms_max", SFX_ST_RMS_MAX), max_short_rms)
    elif cls == "loop":
        chans = normalize([remove_mean(c) for c in chans], peak_db)
        if "rms_max" in opts:
            from synth import rms
            chans = _cap(chans, opts["rms_max"], lambda cs: max(rms(c) for c in cs))
    elif cls == "amb":
        chans = [remove_mean(c) for c in chans]
        from synth import rms
        level = math.sqrt(sum(rms(c) ** 2 for c in chans) / len(chans))
        g = db(opts.get("rms", -28.0)) / max(level, 1e-9)
        chans = [[v * g for v in c] for c in chans]
        chans = limiter(chans, peak_db, release=0.1, circular=True)
    # music is already finished by music.Song.mixdown
    return chans, is_loop


def build_one(name, cls, fn, opts, tmp, keep_wav):
    t0 = time.time()
    chans, is_loop = postprocess(fn(), cls, opts)
    wav = os.path.join(tmp, name + ".wav")
    write_wav(wav, chans)
    ogg = os.path.join(OUT_DIR, name + ".ogg")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "5", ogg],
                   check=True)
    if keep_wav:
        shutil.copy(wav, os.path.join(HERE, "_wav", name + ".wav"))
    st = stats(chans, is_loop)
    st.update(name=name, cls=cls, ch=len(chans), secs=time.time() - t0, kb=os.path.getsize(ogg) / 1024)
    return st


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="comma separated sound names")
    ap.add_argument("--keep-wav", action="store_true", help="also keep WAVs in tools/audio/_wav/")
    ap.add_argument("-j", "--jobs", type=int, default=os.cpu_count() or 4)
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        for n, c, *_ in SOUNDS:
            print(f"{n:18s} {c}")
        return
    todo = SOUNDS
    if a.only:
        want = [s.strip() for s in a.only.split(",") if s.strip()]
        names = {s[0] for s in SOUNDS}
        bad = [w for w in want if w not in names]
        if bad:
            sys.exit(f"unknown sound(s): {', '.join(bad)}  (see --list)")
        todo = [s for s in SOUNDS if s[0] in want]
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg not found on PATH")
    os.makedirs(OUT_DIR, exist_ok=True)
    if a.keep_wav:
        os.makedirs(os.path.join(HERE, "_wav"), exist_ok=True)
    t0 = time.time()
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        # slowest first so the pool stays busy
        order = sorted(todo, key=lambda s: {"music": 0, "amb": 1}.get(s[1], 2))
        with ProcessPoolExecutor(max_workers=max(1, a.jobs)) as ex:
            futs = {ex.submit(build_one, n, c, f, o, tmp, a.keep_wav): n for n, c, f, o in order}
            for fut in as_completed(futs):
                st = fut.result()
                results[st["name"]] = st
                print(f"  built {st['name']:18s} {st['secs']:5.1f}s", flush=True)
    print()
    hdr = f"{'name':18s} {'class':5s} {'ch':>2s} {'dur s':>6s} {'peak dB':>7s} {'RMS dB':>7s} {'DC':>8s} " \
          f"{'seam Δ':>8s} {'slopeΔ':>8s} {'avgstep':>8s} {'KB':>6s}"
    print(hdr)
    print("-" * len(hdr))
    for n, c, *_ in todo:
        s = results[n]
        loop = CLASSES[c][1]
        seam = f"{s['seam']:8.4f}" if loop else f"{'-':>8s}"
        slope = f"{s['slope']:8.4f}" if loop else f"{'-':>8s}"
        step = f"{s['avg_step']:8.4f}" if loop else f"{'-':>8s}"
        print(f"{n:18s} {c:5s} {s['ch']:2d} {s['dur']:6.2f} {s['peak_db']:7.2f} {s['rms_db']:7.2f} "
              f"{s['dc']:8.1e} {seam} {slope} {step} {s['kb']:6.0f}")
    print(f"\n{len(todo)} sounds -> {OUT_DIR}  ({time.time() - t0:.1f}s, {SR} Hz)")


if __name__ == "__main__":
    main()
