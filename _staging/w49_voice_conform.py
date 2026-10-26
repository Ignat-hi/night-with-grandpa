"""Conform the delivered voice WAVs to the durations subtitles.json declares.

Why this exists. The REAPER gate renders came back 48 samples off the manifest
on most files - up to +/-1 ms, in both directions - and
`GrandpaNight.Voice.SubtitleWindowWithinAudio` asserts the manifest's declared
duration against the real sample count with a 1 ms bound (the manifest stores
three decimals, so 0.5 ms is its honest rounding and 1 ms is the ceiling). The
original files sat at exactly 0.500 ms. The renders landed on 1.000 ms, i.e. on
the bound, and the suite went red.

The render is where the length moved: the 24-bit stereo render already carries
the shifted frame count and the mono conversion copies it faithfully, so the
conversion is not at fault. This pass puts the length back on the manifest,
which is the contract the subtitle window is derived from: trim or pad to
exactly round(dur * 48000) frames.

Trim/pad is at most 48 samples (1 ms) - shorter than any phoneme - and the
amount of signal actually discarded is measured and reported, so "nothing
audible was cut" is a number, not a hope.

Usage: python _staging/w49_voice_conform.py
"""
import json
import math
import os
import struct
import sys

SRC = "_staging/w47_gated/voice16"
DST = "_staging/w47_gated/voice16_conformed"
RATE = 48000


def read_mono16(path):
    buf = open(path, "rb").read()
    if buf[:4] != b"RIFF" or buf[8:12] != b"WAVE":
        raise ValueError("%s is not RIFF/WAVE" % path)
    pos, fmt, data = 12, None, None
    while pos + 8 <= len(buf):
        cid = buf[pos:pos + 4]
        csz = struct.unpack("<I", buf[pos + 4:pos + 8])[0]
        body = buf[pos + 8:pos + 8 + csz]
        if cid == b"fmt ":
            fmt = struct.unpack("<HHIIHH", body[:16])
        elif cid == b"data":
            data = body
        pos += 8 + csz + (csz & 1)
    if fmt is None or data is None:
        raise ValueError("%s has no fmt/data chunk" % path)
    tag, ch, rate, _br, _al, bits = fmt
    if (ch, bits, rate) != (1, 16, RATE):
        raise ValueError("%s is %dch/%d-bit/%dHz, expected 1/16/%d"
                         % (path, ch, bits, rate, RATE))
    return data


def write_mono16(path, pcm):
    hdr = struct.pack("<4sI4s4sIHHIIHH4sI",
                      b"RIFF", 36 + len(pcm), b"WAVE",
                      b"fmt ", 16, 1, 1, RATE, RATE * 2, 2, 16,
                      b"data", len(pcm))
    with open(path, "wb") as fh:
        fh.write(hdr + pcm)


def peak_dbfs(pcm):
    """Peak of a little-endian int16 buffer, in dBFS (0 if silent)."""
    peak = 0
    for i in range(0, len(pcm) - 1, 2):
        v = pcm[i] | (pcm[i + 1] << 8)
        if v >= 0x8000:
            v -= 0x10000
        if v < 0:
            v = -v
        if v > peak:
            peak = v
    return 20.0 * math.log10(peak / 32768.0) if peak else float("-inf")


def main():
    rows = json.load(open("Audio/Voice/subtitles.json", encoding="utf-8"))
    os.makedirs(DST, exist_ok=True)

    jobs = []
    for row in rows:
        jobs.append((row["file"], float(row["dur_ru"])))
        jobs.append((row["file_en"], float(row["dur_en"])))

    print("%-24s %8s %8s %8s %10s %10s" %
          ("file", "declared", "before", "after", "dFrames", "cut peak"))
    worst_cut = -999.0
    worst_name = ""
    bad = 0
    for name, declared in jobs:
        src = os.path.join(SRC, name)
        pcm = read_mono16(src)
        before = len(pcm) // 2
        target = int(round(declared * RATE))
        delta = target - before
        cut_peak = float("-inf")
        if delta < 0:
            cut = pcm[target * 2:]
            cut_peak = peak_dbfs(cut)
            pcm = pcm[:target * 2]
            if cut_peak > worst_cut:
                worst_cut, worst_name = cut_peak, name
        elif delta > 0:
            pcm = pcm + b"\x00\x00" * delta
        after = len(pcm) // 2
        if after != target:
            bad += 1
        write_mono16(os.path.join(DST, name), pcm)
        print("%-24s %8.3f %8d %8d %+8d %10s" %
              (name, declared, before, after, delta,
               "%.1f dBFS" % cut_peak if cut_peak > -900 else "-"))

    print()
    print("files: %d   not on target: %d" % (len(jobs), bad))
    if worst_name:
        print("loudest sample discarded by any trim: %.1f dBFS (%s)"
              % (worst_cut, worst_name))
        print("  - below -60 dBFS means the trim removed nothing audible")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
