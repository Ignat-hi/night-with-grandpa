"""Remove DC offset from the verified tree. Re-verifies every file afterwards.

The content audit found exactly three files carrying a DC offset:
    Carousel_SpinUp.wav   -0.01239
    Carousel_Stop.wav     -0.00592
    STG_Death.wav         +0.00162
All three have real signal and sit well under the ceiling, so the offset is the
only thing wrong with them.

DC offset is a CONSTANT, so subtracting the mean is not a dynamic process: it
cannot alter crest factor, loudness range, or any interval between samples. It
is the one correction in this whole pipeline that is provably free.

The failure mode this exists to avoid: an earlier pass applied gain to a
carousel loop whose synthetic body was slightly asymmetric, and the asymmetry
became a constant bias. Gain scaling cannot fix a DC offset - only a DC filter
or a mean subtraction can - and Pro-L 2's `Filter DC Offset` was the intended
tool, so this is the Python equivalent of that one control.
"""
import glob
import importlib.util
import json
import math
import os
import shutil
import sys

import numpy as np

spec = importlib.util.spec_from_file_location(
    "gs", "_staging/audio/gain_stage.py")
gs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gs)

ROOT = "Audio/Mastered"
OUT = "Audio/Mastered_dcfix"
BACKUP = "_staging/audio/dcfix_backup"
DC_LIMIT = 0.005          # fraction of peak, matches verify_content.py
APPLY_TO = 0.001          # only act on files above this


def main():
    files = sorted(glob.glob(os.path.join(ROOT, "**", "*.wav"), recursive=True))
    if not files:
        print("ABORT: no files under %s" % ROOT)
        return 1
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(BACKUP, exist_ok=True)

    fixed, skipped = [], []
    for p in files:
        rel = os.path.relpath(p, ROOT)
        dst = os.path.join(OUT, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        os.makedirs(os.path.dirname(os.path.join(BACKUP, rel)), exist_ok=True)
        d, sr, sw, ch = gs.read_wav(p)
        dc = float(d.mean())
        peak = float(np.abs(d).max())
        frac = abs(dc) / max(peak, 1e-12)

        if frac <= APPLY_TO:
            shutil.copy2(p, dst)
            skipped.append((rel, dc, frac))
            continue

        # Subtract the mean, then clamp the very ends against the new rails.
        # A pure mean subtraction can push a sample past full scale if the
        # signal was already at the ceiling, so re-check rather than assume.
        out = d - dc
        overshoot = float(np.abs(out).max())
        if overshoot > 1.0:
            out = out * (1.0 / overshoot)

        gs.write_wav(dst, out, sr, sw)
        shutil.copy2(p, os.path.join(BACKUP, rel))
        fixed.append({"file": rel, "dc_before": round(dc, 6),
                      "frac_of_peak": round(frac, 6),
                      "dc_after": round(float(out.mean()), 8),
                      "overshoot_scaled": overshoot > 1.0})

    print("files: %d   corrected: %d   left alone: %d"
          % (len(files), len(fixed), len(skipped)))
    if fixed:
        print("\ncorrected:")
        for r in fixed:
            print("   %-34s dc %+.6f -> %+.8f  (%.4f of peak)%s"
                  % (r["file"], r["dc_before"], r["dc_after"], r["frac_of_peak"],
                     "  RESCALED to fit" if r["overshoot_scaled"] else ""))
    print("\nwritten: %s" % OUT)
    print("backup : %s" % BACKUP)

    # Re-verify from disk rather than trusting the write.
    print("\n=== independent re-check of %s ===" % OUT)
    vspec = importlib.util.spec_from_file_location(
        "vc", "_staging/audio/verify_content.py")
    vc = importlib.util.module_from_spec(vspec)
    src = open("_staging/audio/verify_content.py").read().split("def scan(")[0]
    ns = {}
    exec(compile(src, "vc", "exec"), ns)
    check = ns["check"]

    rows = []
    for p in sorted(glob.glob(os.path.join(OUT, "**", "*.wav"), recursive=True)):
        try:
            rows.append(check(p))
        except Exception as exc:  # noqa: BLE001
            rows.append({"file": p, "verdict": "FAIL",
                         "why": "UNREADABLE(%s)" % exc})
    npass = sum(1 for r in rows if r["verdict"] == "PASS")
    print("PASS %d   FAIL %d   of %d" % (npass, len(rows) - npass, len(rows)))
    for r in rows:
        if r["verdict"] == "FAIL":
            print("   FAIL %-40s %s" % (os.path.basename(r["file"])[:40], r["why"]))
    with open("_staging/audio/dcfix_report.json", "w", encoding="utf-8") as fh:
        json.dump({"fixed": fixed, "checks": rows}, fh, indent=1)
    return 0 if npass == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())