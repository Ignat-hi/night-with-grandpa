"""Put the music lane UNDER the dialogue, measured in effective loudness.

WHY THIS EXISTS
The Beta 1 gate enforced a -4.00 dBTP *true-peak ceiling* and passed 12/12. A
peak ceiling is a statement about the tallest sample, not about how loud a cue
sounds: measured integrated loudness across the same 12 files spans 8.2 LU, and
the cue that opens the game plays over the intro dialogue and was LOUDER than it.
The owner heard that immediately - "some music is still very loud" - and no
ceiling test could have caught it.

THE MODEL
What a player hears is file loudness PLUS the playback gain of the path that
started the clip, and this project has three paths with three different gains:

    bed          SetMusicBed(..., GMusicBedTrimDb)          -8.0 dB
    music 1-shot PlayMusicOneShot(..., MusicStingerTrimDb)  -3.0 dB
    jumpscare    PlayOneShot(..., JumpscareStingerGainDb)    0.0 dB

So the acceptance test is EFFECTIVE loudness (file LUFS + path gain), not file
LUFS. Reference: the 44 delivered dialogue files measure a median of -20.4 LUFS,
and dialogue has to stay intelligible, so music is targeted 5.6 dB below it:

    cutscene score / ambience / beds   effective -26.0 LUFS
    stingers                           effective -22.0 LUFS

Only cues above their target are attenuated. Nothing is lifted, so the quiet
death/lose cues (never wired to a caller) and the deliberate dynamic range stay.

WHAT IT DOES NOT DO
No peak, duration or container change: it is a constant gain on 24-bit PCM, so
the file length in frames is byte-for-byte unchanged and the -4.00 dBTP ceiling
can only move down. Length matters because GNSubtitleTests compares the declared
duration against the real sample count at a 1 ms bound.
"""
import json
import os
import struct
import subprocess
import sys

MEASURE = os.path.join(".tools", "audio", "measure_wav.py")
MUSIC = os.path.join("Audio", "Music")
VOICE = os.path.join("Audio", "Voice")

# (file target as effective minus path gain, path gain)
PATH_GAIN = {
    "bed": -8.0,
    "cutscene": -3.0,
    "stinger": -3.0,
    "jumpscare": 0.0,
}
TARGET_EFFECTIVE = {
    "bed": -26.0,
    "cutscene": -26.0,
    "stinger": -22.0,
    "jumpscare": -22.0,
}


def role_of(stem):
    if stem in ("STG_Jumpscare",):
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


def apply_gain(path, gain_db):
    """Scale every 24-bit sample by a constant, in place, without resizing."""
    with open(path, "rb") as fh:
        buf = bytearray(fh.read())
    if buf[:4] != b"RIFF" or buf[8:12] != b"WAVE":
        raise ValueError("not RIFF/WAVE: " + path)

    pos, fmt, data_at, data_len = 12, None, None, None
    while pos + 8 <= len(buf):
        cid = buf[pos:pos + 4]
        csz = struct.unpack("<I", buf[pos + 4:pos + 8])[0]
        if cid == b"fmt ":
            fmt = struct.unpack("<HHIIHH", bytes(buf[pos + 8:pos + 24]))
        elif cid == b"data":
            data_at, data_len = pos + 8, csz
            break
        pos += 8 + csz + (csz & 1)

    if fmt is None or data_at is None:
        raise ValueError("missing fmt/data chunk: " + path)
    if fmt[5] != 24:
        raise ValueError("%s is %d-bit; this script handles 24-bit only" % (path, fmt[5]))

    g = 10.0 ** (gain_db / 20.0)
    hi, lo = 8388607, -8388608
    pack = struct.Struct("<i").pack
    view = memoryview(buf)
    for off in range(data_at, data_at + data_len, 3):
        v = buf[off] | (buf[off + 1] << 8) | (buf[off + 2] << 16)
        if v & 0x800000:
            v -= 0x1000000
        s = int(round(v * g))
        if s > hi:
            s = hi
        elif s < lo:
            s = lo
        if s < 0:
            s += 0x1000000
        view[off:off + 3] = pack(s)[0:3]

    with open(path, "wb") as fh:
        fh.write(bytes(buf))


def dialogue_reference():
    rows = []
    for name in sorted(os.listdir(VOICE)):
        if not name.lower().endswith(".wav"):
            continue
        rows.append(measure(os.path.join(VOICE, name))["loudness"]["integrated_lufs"])
    rows.sort()
    n = len(rows)
    median = rows[n // 2] if n % 2 else (rows[n // 2 - 1] + rows[n // 2]) / 2.0
    return median, len(rows), rows[0], rows[-1]


def main():
    apply = "--apply" in sys.argv

    median, nvoice, vmin, vmax = dialogue_reference()
    print("dialogue reference: %d files, median %.1f LUFS (%.1f .. %.1f)"
          % (nvoice, median, vmin, vmax))
    print("music is targeted %.1f dB under that median" % abs(TARGET_EFFECTIVE["bed"] - median))
    print()

    plan = []
    for name in sorted(f for f in os.listdir(MUSIC) if f.lower().endswith(".wav")):
        stem = os.path.splitext(name)[0]
        role = role_of(stem)
        before = measure(os.path.join(MUSIC, name))
        lufs = before["loudness"]["integrated_lufs"]
        tp = before["levels"]["true_peak_4x_dbfs"]
        gain = PATH_GAIN[role]
        target_file = TARGET_EFFECTIVE[role] - gain
        trim = min(0.0, round(target_file - lufs, 2))  # never lift
        plan.append(dict(file=name, role=role, path_gain=gain, lufs_before=lufs,
                         effective_before=round(lufs + gain, 1),
                         target_file=round(target_file, 1), trim_db=trim,
                         tp_before=tp))

    print("%-28s %-9s %6s %8s %9s %7s %7s"
          % ("file", "role", "path", "LUFS", "effective", "target", "trim"))
    for p in plan:
        print("%-28s %-9s %6.1f %8.1f %9.1f %7.1f %7.2f"
              % (p["file"], p["role"], p["path_gain"], p["lufs_before"],
                 p["effective_before"], p["target_file"], p["trim_db"]))

    todo = [p for p in plan if p["trim_db"] < 0]
    print()
    print("files needing attenuation: %d of %d" % (len(todo), len(plan)))
    for p in todo:
        print("   %-28s %+.2f dB" % (p["file"], p["trim_db"]))

    if not apply:
        print()
        print("DRY RUN - pass --apply to write. Nothing changed.")
        with open(os.path.join("_staging", "w50_music_loudness_plan.json"), "w",
                  encoding="utf-8") as fh:
            json.dump(dict(dialogue_median_lufs=median, path_gain=PATH_GAIN,
                           target_effective=TARGET_EFFECTIVE, rows=plan), fh, indent=2)
        print("wrote _staging/w50_music_loudness_plan.json")
        return 0

    for p in todo:
        apply_gain(os.path.join(MUSIC, p["file"]), p["trim_db"])

    print()
    print("applied - re-measuring from disk:")
    print("%-28s %8s %8s %9s %8s" % ("file", "LUFS", "dBTP", "effective", "verdict"))
    rows, npass, worst_tp = [], 0, -99.0
    for p in plan:
        after = measure(os.path.join(MUSIC, p["file"]))
        lufs = after["loudness"]["integrated_lufs"]
        tp = after["levels"]["true_peak_4x_dbfs"]
        eff = lufs + p["path_gain"]
        clip = any(c.get("clipping") for c in after["levels"]["per_channel"])
        ok = eff <= TARGET_EFFECTIVE[p["role"]] + 0.1 and tp <= -4.0 and not clip
        npass += 1 if ok else 0
        worst_tp = max(worst_tp, tp)
        rows.append(dict(file=p["file"], role=p["role"], path_gain=p["path_gain"],
                         lufs=lufs, effective=round(eff, 2), tp=tp,
                         trim_db=p["trim_db"], verdict="PASS" if ok else "FAIL"))
        print("%-28s %8.1f %8.3f %9.1f %8s"
              % (p["file"], lufs, tp, eff, "PASS" if ok else "FAIL"))

    effs = [r["effective"] for r in rows]
    print()
    print("pass %d of %d   effective range %.1f .. %.1f LUFS   worst true peak %.3f dBTP"
          % (npass, len(rows), min(effs), max(effs), worst_tp))
    print("dialogue median %.1f LUFS -> quietest music sits %.1f dB under it"
          % (median, median - max(effs)))

    with open(os.path.join("_staging", "w50_music_loudness_after.json"), "w",
              encoding="utf-8") as fh:
        json.dump(dict(dialogue_median_lufs=median, ceiling_dbtp=-4.0,
                       path_gain=PATH_GAIN, target_effective=TARGET_EFFECTIVE,
                       count=len(rows), pass_=npass, rows=rows), fh, indent=2)
    print("wrote _staging/w50_music_loudness_after.json")
    return 0 if npass == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
