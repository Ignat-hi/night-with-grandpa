# -*- coding: utf-8 -*-
"""Pull render-log aggregates (time, RTF, VRAM) and duration totals."""
import json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import soundfile as sf
import glob

UP = r"E:\GNight\Audio\Voice_Upgrade"
LOGS = r"E:\GNight\.tools\tts\logs"
BASE = r"E:\GNight\Audio\Voice"

print("=" * 92)
print("RENDER COST + VRAM  (per-line, from each pack's _render_log.json)")
print("-" * 92)
print(f"{'pack':14s} {'n':>3s} {'load_s':>8s} {'total_gen_s':>12s} {'mean_s':>8s} "
      f"{'RTF mean':>9s} {'VRAM peak GiB':>14s} {'native SR':>10s} {'resampled?':>11s}")
print("-" * 92)
for pack, d in (("voxcpm2", UP + r"\voxcpm2"), ("chatterbox", UP + r"\chatterbox")):
    f = os.path.join(d, "_render_log.json")
    if not os.path.exists(f):
        continue
    L = json.load(open(f, encoding="utf-8"))
    g = [v["gen_s"] for v in L.values()]
    r = [v["rtf"] for v in L.values()]
    v = [x["vram_peak_gib"] for x in L.values()]
    resamp = any("resampled" in x for x in L.values())
    sr = "24k->48k" if resamp else "48k native"
    print(f"{pack:14s} {len(L):3d} {'-':>8s} {sum(g):12.0f} {np.mean(g):8.1f} "
          f"{np.mean(r):9.2f} {max(v):14.2f} {sr:>10s} {str(resamp):>11s}")

print("\n" + "=" * 92)
print("TOTAL AUDIO DURATION of the 44-line pack (seconds)")
print("-" * 92)
for name, d in (("xtts_v2 (shipped)", BASE), ("voxcpm2", UP + r"\voxcpm2"),
                ("chatterbox", UP + r"\chatterbox")):
    tot, n = 0.0, 0
    for p in glob.glob(os.path.join(d, "*.wav")):
        i = sf.info(p)
        tot += i.frames / i.samplerate
        n += 1
    print(f"  {name:20s} n={n:3d}  {tot:7.2f} s")

print("\n" + "=" * 92)
print("RMS LOUDNESS SPREAD per character (the mix problem: peak-normalised, not loudness-normalised)")
print("-" * 92)
for name, d in (("xtts_v2 (shipped)", BASE), ("voxcpm2", UP + r"\voxcpm2"),
                ("chatterbox", UP + r"\chatterbox")):
    per = {}
    for p in glob.glob(os.path.join(d, "*.wav")):
        b = os.path.basename(p)
        ch = b.split("_")[0]
        x, sr = sf.read(p, dtype="float64")
        if x.ndim > 1:
            x = x.mean(axis=1)
        rms = 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)
        per.setdefault(ch, []).append(rms)
    parts = "  ".join(f"{c} {np.mean(v):6.2f}" for c, v in sorted(per.items()))
    allr = [r for v in per.values() for r in v]
    print(f"  {name:20s} {parts}   | all {max(allr)-min(allr):5.2f} dB")
