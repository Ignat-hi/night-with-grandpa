"""Recompute the w50 effective-loudness gate on the 12 top-level music cues.

Identical model and constants to _staging/w50_music_loudness.py:
  role_of(), PATH_GAIN, TARGET_EFFECTIVE, verdict
    eff = file LUFS + path gain
    PASS iff eff <= target + 0.1 and true_peak <= -4.0 and no channel clips
Reference dialogue median is read from _staging/w50_music_loudness_after.json
(NOT re-measured: Audio/Voice is outside this lane).

Writes its JSON under _staging/roadmap/ so no shared staging file is touched.
"""
import json
import os
import subprocess
import sys

ROOT = r"E:\GNight"
MEASURE = os.path.join(ROOT, ".tools", "audio", "measure_wav.py")
MUSIC = os.path.join(ROOT, "Audio", "Music")
REF = os.path.join(ROOT, "_staging", "w50_music_loudness_after.json")

PATH_GAIN = {"bed": -8.0, "cutscene": -3.0, "stinger": -3.0, "jumpscare": 0.0}
TARGET_EFFECTIVE = {"bed": -26.0, "cutscene": -26.0, "stinger": -22.0,
                    "jumpscare": -22.0}


def role_of(stem):
    if stem == "STG_Jumpscare":
        return "jumpscare"
    if stem.startswith("STG_"):
        return "stinger"
    if stem.startswith("CS_"):
        return "cutscene"
    return "bed"


def measure(path):
    out = subprocess.run([sys.executable, MEASURE, path, "--json"],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def main():
    out_path = sys.argv[1]
    root = sys.argv[2] if len(sys.argv) > 2 else MUSIC
    with open(REF, encoding="utf-8") as fh:
        ref = json.load(fh)
    median = ref["dialogue_median_lufs"]

    rows, npass, worst_tp = [], 0, -999.0
    for name in sorted(f for f in os.listdir(root) if f.lower().endswith(".wav")):
        stem = os.path.splitext(name)[0]
        role = role_of(stem)
        m = measure(os.path.join(root, name))
        lufs = m["loudness"]["integrated_lufs"]
        tp = m["levels"]["true_peak_4x_dbfs"]
        eff = lufs + PATH_GAIN[role]
        clip = sum(1 for c in m["levels"]["per_channel"]
                   if c.get("clipping") or c.get("peak_dbfs", -999) > 0.0)
        ok = eff <= TARGET_EFFECTIVE[role] + 0.1 and tp <= -4.0 and clip == 0
        npass += 1 if ok else 0
        worst_tp = max(worst_tp, tp)
        rows.append(dict(file=name, role=role, path_gain=PATH_GAIN[role],
                         lufs=lufs, effective=round(eff, 2), tp=tp,
                         clipped_channels=clip,
                         verdict="PASS" if ok else "FAIL"))
    payload = dict(instrument=".tools/audio/measure_wav.py (4x oversampled true peak)",
                   dialogue_median_lufs=median, ceiling_dbtp=-4.0,
                   path_gain=PATH_GAIN, target_effective=TARGET_EFFECTIVE,
                   root=os.path.abspath(root), count=len(rows), pass_=npass,
                   fail=len(rows) - npass, rows=rows)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    for r in rows:
        print("%-28s %-9s LUFS %8.2f  eff %8.2f  tp %8.3f  clip %d  %s"
              % (r["file"], r["role"], r["lufs"], r["effective"], r["tp"],
                 r["clipped_channels"], r["verdict"]))
    print("pass %d of %d   worst true peak %.3f dBTP   dialogue median %.3f"
          % (npass, len(rows), worst_tp, median))
    return 0 if npass == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
