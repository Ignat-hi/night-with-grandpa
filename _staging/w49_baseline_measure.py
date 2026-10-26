"""Measure the audio Beta 0 shipped, straight out of git.

The gate's premise is a baseline - "how far over the -4 dBTP ceiling were the
files that shipped" - and until now that number was inherited from a previous
session's notes. Inherited numbers are how this project's docs acquired most of
their errors, so this re-derives it from the only artefact that cannot drift:
the blobs at HEAD, which are the bytes the Beta 0 archive was built from.

Writes _staging/w49_baseline_verify.json next to a working copy of each file.

Usage: python _staging/w49_baseline_measure.py
"""
import json
import os
import subprocess
import sys

MEASURE = os.path.join(".tools", "audio", "measure_wav.py")
OUT = os.path.join("_staging", "w49_baseline_verify.json")
WORK = os.path.join("_staging", "w49_baseline")
CEIL = -4.0


def head_list(folder):
    """Every *.wav tracked at HEAD directly inside folder.

    Subfolders are excluded deliberately: Audio/Music also carries PCM16/ and
    LOSSY_TIER_OGG/ deliveries, and those are different (already attenuated)
    artefacts. The archive ships the top-level files, so the baseline must be
    the top-level files. A basename-matched flatten would silently overwrite one
    copy with the other.
    """
    out = subprocess.run(["git", "ls-tree", "-r", "--name-only", "HEAD", folder],
                         capture_output=True, text=True, check=True).stdout
    return [p for p in out.splitlines()
            if p.lower().endswith(".wav") and os.path.dirname(p) == folder]


def analyse(path):
    r = subprocess.run([sys.executable, MEASURE, path, "--json"],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def main():
    rows = []
    for lane, folder in (("music", "Audio/Music"), ("voice", "Audio/Voice")):
        paths = head_list(folder)
        dest = os.path.join(WORK, lane)
        os.makedirs(dest, exist_ok=True)
        for p in paths:
            blob = subprocess.run(["git", "show", "HEAD:" + p],
                                  capture_output=True, check=True).stdout
            local = os.path.join(dest, os.path.basename(p))
            with open(local, "wb") as fh:
                fh.write(blob)
            a = analyse(local)
            c = a["container"]
            tp = a["levels"]["true_peak_4x_dbfs"]
            rows.append(dict(
                lane=lane, file=os.path.basename(p),
                rate=c["sample_rate_hz"], bits=c["bit_depth"], ch=c["channels"],
                dur_s=c["duration_s"], bytes=len(blob),
                sample_peak_dbfs=a["levels"]["sample_peak_dbfs"],
                true_peak_dbtp=tp,
                integrated_lufs=a["loudness"]["integrated_lufs"],
                lra_lu=a["loudness"]["loudness_range_lu"],
                over_ceiling=tp > CEIL,
            ))

    for lane in ("music", "voice"):
        sub = [r for r in rows if r["lane"] == lane]
        over = [r for r in sub if r["over_ceiling"]]
        worst = max(sub, key=lambda r: r["true_peak_dbtp"])
        lufs = [r["integrated_lufs"] for r in sub]
        print("%-6s n=%-2d  over %.1f dBTP: %d  worst %-24s %+.3f  LUFS %.1f..%.1f  containers %s"
              % (lane, len(sub), CEIL, len(over), worst["file"], worst["true_peak_dbtp"],
                 min(lufs), max(lufs),
                 sorted({(r["ch"], r["bits"], r["rate"]) for r in sub})))

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(dict(ceiling_dbtp=CEIL, count=len(rows), rows=rows), fh, indent=2)
    print("wrote " + OUT)


if __name__ == "__main__":
    main()
