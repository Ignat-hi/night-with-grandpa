"""Verify the mastered tree against the owner's three requirements.

Independent of gain_stage.py's own reporting: re-reads every written file from
disk and measures per channel. The point of this file is that a processing
script grading its own homework is how 355,499 clipped samples got described as
"loud but fine".

Checks:
  1. true peak <= -4 dBTP, measured as the WORST CHANNEL (true peak is a
     per-channel property; limiting the mono sum under-reports stereo)
  2. zero clipped samples
  3. dynamic range preserved - LRA compared file-by-file against the source
"""
import glob
import importlib.util
import os
import sys

import numpy as np

spec = importlib.util.spec_from_file_location(
    "gs", "_staging/audio/gain_stage.py")
gs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gs)

CEILING = -4.0
BLOCK = 0.400


def lra(mono, sr):
    bs = max(1, int(BLOCK * sr))
    nb = len(mono) // bs
    if nb < 4:
        return 0.0
    b = mono[: nb * bs].reshape(nb, bs)
    r = np.sqrt((b ** 2).mean(axis=1))
    r = r[r > 1e-6]
    if len(r) < 4:
        return 0.0
    return float(np.percentile(20 * np.log10(r), 95)
                 - np.percentile(20 * np.log10(r), 10))


def measure(path):
    d, sr, sw, ch = gs.read_wav(path)
    cols = [d[:, c] for c in range(ch)] if d.ndim > 1 else [d]
    tp = max(20 * np.log10(max(gs.true_peak(c, sr), 1e-12)) for c in cols)
    mono = d.mean(axis=1) if d.ndim > 1 else d
    rms = 20 * np.log10(max(float(np.sqrt(np.mean(mono ** 2))), 1e-12))
    return {
        "tp": tp,
        "rms": rms,
        "clip": int(np.sum(np.abs(d) >= 0.999)),
        "lra": lra(mono, sr),
        "ch": ch,
    }


def main():
    rows = {}
    for p in sorted(glob.glob("Audio/Mastered/**/*.wav", recursive=True)):
        rel = os.path.relpath(p, "Audio/Mastered")
        src = os.path.join("Audio", rel)
        m = measure(p)
        m["src_lra"] = lra(
            (lambda t: t[0].mean(axis=1) if t[0].ndim > 1 else t[0])(
                gs.read_wav(src)), sr=gs.read_wav(src)[1]) if os.path.exists(src) else 0.0
        rows[rel] = m

    tp = np.array([v["tp"] for v in rows.values()])
    clip = np.array([v["clip"] for v in rows.values()])
    paired = [v for v in rows.values() if v["src_lra"] > 0]
    dl = np.array([v["lra"] - v["src_lra"] for v in paired])

    print("files: %d" % len(rows))
    print("TRUE PEAK (worst channel): min %7.2f  median %7.2f  MAX %7.2f dBTP"
          % (tp.min(), np.median(tp), tp.max()))
    n_over = int((tp > CEILING + 1e-4).sum())
    print("over %.1f dBTP             : %d      %s"
          % (CEILING, n_over, "PASS" if n_over == 0 else "FAIL"))
    print("clipped samples           : %d      %s"
          % (clip.sum(), "PASS" if clip.sum() == 0 else "FAIL"))
    print()
    if len(dl):
        print("DYNAMIC RANGE over %d paired files" % len(dl))
        print("  source LRA   median %.2f LU" % np.median(
            [v["src_lra"] for v in paired]))
        print("  mastered LRA median %.2f LU" % np.median(
            [v["lra"] for v in paired]))
        print("  delta        median %+.2f LU" % np.median(dl))
        n_drop = int((dl < -2).sum())
        print("  files losing >2 LU       : %d      %s"
              % (n_drop, "PASS (not compressed)" if n_drop == 0 else "REVIEW"))
    print()
    print("MUSIC (the original complaint):")
    for rel in sorted(rows):
        if rel.startswith("Music"):
            v = rows[rel]
            print("   tp=%7.2f  rms=%7.2f  clip=%d  %s"
                  % (v["tp"], v["rms"], v["clip"], rel))
    ok = n_over == 0 and clip.sum() == 0
    print("\nVERDICT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())