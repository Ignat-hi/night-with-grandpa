"""Build the render manifest for the Pro-L 2 batch, from the ORIGINAL sources.

Corrects a design flaw: the first version pointed at Audio/Mastered/, which is
ALREADY gain-staged by the Python pass, so REAPER would have applied the gain
twice. Since the owner wants Pro-L 2 exclusively, the chain runs on the
untouched sources in Audio/Music, Audio/Voice and Audio/Generated.

Gain is LINEAR fader level in dB, derived from the already-measured RMS in
_staging/audio/loudness_report.json (produced by measure_loudness.py). Policy is
ATTENUATE-ONLY with no boost:

  * the measured set already over-ceilings 44 files and clipping 10, and its
    RMS spread is 25-27 dB, so the loud material is the problem;
  * the owner said the music was blasting, so nothing may be made louder;
  * boost is what wrecked a first attempt - +17.3 dB on Door_Swing.wav shoved
    its peaks to +3.6 dBTP and raised its noise floor by the same amount.

Pro-L 2 does ceiling / DC removal / dither / oversampling. The fader does gain.
Nothing compresses.
"""
import glob
import json
import os
import sys

LOUD = "_staging/audio/loudness_report.json"
OUT = "_staging/audio/file_manifest.txt"
ROOTS = ("Audio/Music/", "Audio/Voice/", "Audio/Generated/")

GROUP_TARGET = {"music_bed": -20.0, "music_cue": -16.0, "sfx": -22.0,
                "voice": -18.0, "stinger": -14.0}
MAX_BOOST = 0.0

RULES = [
    ("stinger", ("stinger", "jumpscare", "_death", "scream")),
    ("music_bed", ("ambient", "bed", "roomtone", "room_tone", "rain_", "wind_")),
    ("music_cue", ("mus_", "stg_", "cs_", "chase", "escape", "dawn", "arrival",
                   "discovery", "midpoint", "finale", "tension", "menu")),
]


def classify(rel):
    p = rel.lower().replace("\\", "/")
    base = p.rsplit("/", 1)[-1]
    if p.startswith("voice/") or "/voice" in p:
        return "voice"
    if p.startswith("music/"):
        for tok in ("ambient", "bed", "roomtone", "rain_", "wind_"):
            if tok in base:
                return "music_bed"
        return "music_cue"
    for group, toks in RULES:
        for tok in toks:
            if tok in base:
                return group
    return "sfx"


def norm_key(p):
    return p.replace("\\", "/").lstrip("./").lower()


def main():
    if not os.path.exists(LOUD):
        print("ABORT: %s missing - run measure_loudness.py first" % LOUD)
        return 1
    with open(LOUD, encoding="utf-8") as fh:
        report = json.load(fh)

    rms_by_key, ch_by_key, sr_by_key = {}, {}, {}
    for r in report["files"]:
        if "error" in r:
            continue
        k = norm_key(r["file"])
        rms_by_key[k] = r["rms_dbfs"]
        ch_by_key[k] = r["ch"]
        sr_by_key[k] = r["sr"]

    lines, missing = [], []
    for src in sorted(glob.glob("Audio/**/*.wav", recursive=True)):
        rel = src.replace("\\", "/")
        if any(rel.startswith(x) for x in ROOTS) is False:
            continue
        if rel.startswith("Audio/Mastered") or rel.startswith("Audio/Rendered") \
                or rel.startswith("Audio/Voice_Upgrade") or rel.startswith("Audio/REAPER"):
            continue
        k = norm_key(src)
        if k not in rms_by_key:
            missing.append(src)
            continue
        relin = rel[len("Audio/"):]
        group = classify(relin)
        target = GROUP_TARGET[group]
        gain = min(target - rms_by_key[k], MAX_BOOST)
        # ABSOLUTE source path. Relative paths resolve to zero-length sources
        # in an unsaved project, which is what produced "Render Error: Nothing to
        # render!" on all 155 jobs (rendered: 0 failed: 155).
        abs_src = os.path.abspath(src).replace("\\", "/")
        lines.append("%s\t%s\t%.3f\t%d\t%d"
                     % (abs_src, relin, gain, ch_by_key[k], sr_by_key[k]))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")

    cuts = [l for l in lines if float(l.split("\t")[2]) < 0]
    print("wrote %s" % OUT)
    print("entries: %d   attenuated: %d   untouched: %d"
          % (len(lines), len(cuts), len(lines) - len(cuts)))
    print("sources with no measurement: %d" % len(missing))
    for m in missing[:6]:
        print("   %s" % m)
    print()
    print("largest cuts (these are the 'blasting' files):")
    for l in sorted(lines, key=lambda x: float(x.split("\t")[2]))[:6]:
        p = l.split("\t")
        print("   %7.2f dB  %s" % (float(p[2]), p[1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())