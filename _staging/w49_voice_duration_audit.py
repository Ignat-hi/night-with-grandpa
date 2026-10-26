"""Why voice durations moved off the manifest, and where.

The suite turned `GrandpaNight.Voice.SubtitleWindowWithinAudio` red after the
audio pass. The test compares the manifest's declared duration (three decimals,
so the largest honest rounding error is 0.5 ms) with the real sample count of
each WAV, bound at 1 ms. It was green before this session's re-render, so the
question is not "is the test wrong" but "which files changed length, and by how
many samples".

Three durations per file:
  HEAD     - the blob in git, i.e. what the green run measured
  current  - what is installed now, i.e. what ships
  manifest - the declared dur_ru / dur_en

Usage: python _staging/w49_voice_duration_audit.py
"""
import json
import struct
import subprocess

RATE_EXPECTED = 48000


def parse_riff(buf):
    """Return (channels, bits, rate, frames, dur).

    Minimal RIFF walk: everything we need is in 'fmt ' and 'data'. Deliberately
    strict - a malformed header should raise here rather than surface as a
    confusing duration later.
    """
    if buf[:4] != b"RIFF" or buf[8:12] != b"WAVE":
        raise ValueError("not a RIFF/WAVE file")
    pos = 12
    fmt = None
    frames = None
    while pos + 8 <= len(buf):
        cid = buf[pos:pos + 4]
        csz = struct.unpack("<I", buf[pos + 4:pos + 8])[0]
        body = buf[pos + 8:pos + 8 + csz]
        if cid == b"fmt ":
            tag, ch, rate, _brate, _align, bits = struct.unpack("<HHIIHH", body[:16])
            fmt = (tag, ch, rate, bits)
        elif cid == b"data":
            frames = csz // ((fmt[1] * fmt[3]) // 8)
        pos += 8 + csz + (csz & 1)
    if fmt is None or frames is None:
        raise ValueError("no fmt/data chunk")
    tag, ch, rate, bits = fmt
    return ch, bits, rate, frames, frames / float(rate)


def head_bytes(path):
    return subprocess.run(["git", "show", "HEAD:" + path],
                          capture_output=True, check=True).stdout


def main():
    manifest = json.load(open("Audio/Voice/subtitles.json", encoding="utf-8"))
    # The manifest is a list of rows under some key; find it without guessing.
    rows = manifest
    if isinstance(manifest, dict):
        for key in ("rows", "lines", "entries", "voice"):
            if key in manifest:
                rows = manifest[key]
                break
    print("manifest rows: %d   top-level keys: %s"
          % (len(rows), list(manifest.keys())[:6] if isinstance(manifest, dict) else "-"))

    declared = {}
    for row in rows:
        # The Russian file is plain "file"; only English has a suffixed key.
        # Reading "file_ru" found nothing, so an earlier version of this audit
        # silently reported 22 files instead of 44 and the "21 of 22" line in the
        # receipt was really "21 of the 22 English ones".
        if "file" in row and "dur_ru" in row:
            declared[row["file"]] = float(row["dur_ru"])
        if "file_en" in row and "dur_en" in row:
            declared[row["file_en"]] = float(row["dur_en"])

    worst = []
    print()
    print("%-24s %10s %10s %10s %9s %9s" %
          ("file", "HEAD frames", "now frames", "dFrames", "HEAD d_ms", "now d_ms"))
    for name in sorted(declared):
        path = "Audio/Voice/" + name
        ch_h, bits_h, rate_h, frames_h, dur_h = parse_riff(head_bytes(path))
        ch_n, bits_n, rate_n, frames_n, dur_n = parse_riff(open(path, "rb").read())
        man = declared[name]
        head_ms = (dur_h - man) * 1000.0
        now_ms = (dur_n - man) * 1000.0
        worst.append((name, frames_n - frames_h, head_ms, now_ms, ch_n, bits_n, rate_n))
        flag = ""
        if abs(now_ms) > 1.0:
            flag = "  <-- OVER BOUND"
        elif abs(now_ms) > 0.5:
            flag = "  <-- outside the manifest's own rounding"
        print("%-24s %10d %10d %+10d %+9.3f %+9.3f%s"
              % (name, frames_h, frames_n, frames_n - frames_h, head_ms, now_ms, flag))

    print()
    d = [w[1] for w in worst]
    print("frame delta: min %+d  max %+d   files changed: %d/%d"
          % (min(d), max(d), sum(1 for x in d if x), len(d)))
    hm = [abs(w[2]) for w in worst]
    nm = [abs(w[3]) for w in worst]
    print("|HEAD - manifest| worst %.3f ms   |now - manifest| worst %.3f ms"
          % (max(hm), max(nm)))
    print("containers now: %s"
          % sorted({(w[4], w[5], w[6]) for w in worst}))


if __name__ == "__main__":
    main()
