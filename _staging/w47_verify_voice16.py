"""Verify the INSTALLED voice tree against the container the voice path accepts.

Separate from w47_verify.py on purpose: that one gates the music contract
(48000/24/2), and reusing it here would have reported the mono files as failures
for being correct. The voice contract is 48000 Hz, 16-bit, 1 channel, with the
same -4.00 dBTP true-peak ceiling.

Scope, stated because the filename overstates it: this checks CONTAINER and PEAK
per file, plus set completeness against the manifest. It does not check duration
against the manifest (that is w49_voice_duration_audit.py) and it does not prove
anything about playback (that is the packaged run's `voice play ... drift_ms`).
"""
import json
import os
import subprocess
import sys

MEASURE = os.path.join(".tools", "audio", "measure_wav.py")
CEIL = -4.0
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join("Audio", "Voice")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join("_staging", "w47_installed_voice16.json")


def measure(path):
    out = subprocess.run([sys.executable, MEASURE, path, "--json"],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def expected_from_manifest(root):
    """Every voice file the manifest promises, or None when there is no manifest.

    Without this the pass count is only a statement about the files that happen
    to be in the folder: delete ten lines and it still reports 100% PASS.
    """
    path = os.path.join(root, "subtitles.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        rows = json.load(fh)
    names = set()
    for row in rows:
        # The Russian file is plain "file"; only English carries a suffix.
        if "file" in row:
            names.add(row["file"])
        if "file_en" in row:
            names.add(row["file_en"])
    return names


def main():
    files = sorted(f for f in os.listdir(ROOT) if f.lower().endswith(".wav"))
    expected = expected_from_manifest(ROOT)

    rows, npass = [], 0
    for name in files:
        m = measure(os.path.join(ROOT, name))
        c, lv = m["container"], m["levels"]
        tp = lv["true_peak_4x_dbfs"]
        ok = (c["sample_rate_hz"] == 48000 and c["bit_depth"] == 16
              and c["channels"] == 1 and tp <= CEIL)
        npass += 1 if ok else 0
        rows.append(dict(file=name, rate=c["sample_rate_hz"], bits=c["bit_depth"],
                         ch=c["channels"], dur_s=c["duration_s"],
                         sample_peak_dbfs=lv["sample_peak_dbfs"],
                         true_peak_dbtp=tp, verdict="PASS" if ok else "FAIL"))

    worst = max(rows, key=lambda r: r["true_peak_dbtp"]) if rows else None

    missing, extra = [], []
    if expected is not None:
        found = {r["file"] for r in rows}
        missing = sorted(expected - found)
        extra = sorted(found - expected)

    result = dict(root=ROOT, ceiling_dbtp=CEIL, count=len(rows),
                  pass_=npass, fail=len(rows) - npass,
                  manifest_files=len(expected) if expected is not None else None,
                  missing=missing, extra=extra,
                  rows=rows)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)

    print("%s: files=%d pass=%d fail=%d" % (ROOT, len(rows), npass, len(rows) - npass))
    if expected is not None:
        print("manifest: expects %d files, missing %d, extra %d"
              % (len(expected), len(missing), len(extra)))
        for name in missing:
            print("  MISSING from disk: " + name)
        for name in extra:
            print("  EXTRA on disk (not in manifest): " + name)
    else:
        print("manifest: none found in %s - set completeness NOT checked" % ROOT)
    if worst:
        print("worst: %s %.3f dBTP (%dHz/%dbit/%dch)"
              % (worst["file"], worst["true_peak_dbtp"], worst["rate"], worst["bits"], worst["ch"]))
    for r in rows:
        if r["verdict"] != "PASS":
            print("  FAIL %s %dHz/%dbit/%dch tp=%.3f"
                  % (r["file"], r["rate"], r["bits"], r["ch"], r["true_peak_dbtp"]))
    print("wrote " + OUT)

    # A silent gap in coverage is a failure, not a quiet pass.
    return 1 if (missing or extra or npass != len(rows)) else 0


if __name__ == "__main__":
    sys.exit(main())
