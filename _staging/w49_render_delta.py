"""What the REAPER render did to each voice file, before any conforming.

The receipt claims the render moved files by tens of samples and put four of them
on the subtitle test's 1 ms bound. The conform erased that evidence from the
installed tree, so this re-derives it from the two trees that still hold it:

  HEAD                     - the files the green suite run measured
  _staging/.../voice16     - the 24-bit renders after the mono conversion,
                             i.e. exactly what the first post-gate suite ran against

Output is the artifact behind "37 of 44 files, -38...+43 samples".
"""
import io
import json
import struct
import subprocess


def riff(buf):
    if buf[:4] != b"RIFF" or buf[8:12] != b"WAVE":
        raise ValueError("not RIFF/WAVE")
    pos, fmt, frames = 12, None, None
    while pos + 8 <= len(buf):
        cid = buf[pos:pos + 4]
        csz = struct.unpack("<I", buf[pos + 4:pos + 8])[0]
        body = buf[pos + 8:pos + 8 + csz]
        if cid == b"fmt ":
            fmt = struct.unpack("<HHIIHH", body[:16])
        elif cid == b"data":
            # blockAlign is fmt[4]; fmt[3] is byteRate, which is ~rate*blockAlign
            # and silently divides frames down to a handful.
            frames = csz // fmt[4]
        pos += 8 + csz + (csz & 1)
    return fmt[1], fmt[2], frames  # channels, rate, frames


def main():
    rows = json.load(io.open("Audio/Voice/subtitles.json", encoding="utf-8"))
    names = []
    for r in rows:
        names.append(r["file"])
        names.append(r["file_en"])

    print("%-24s %9s %9s %8s %9s" % ("file", "HEAD", "rendered", "dFrames", "d_ms"))
    deltas = []
    over = []
    for name in names:
        head = riff(subprocess.run(["git", "show", "HEAD:Audio/Voice/" + name],
                                   capture_output=True, check=True).stdout)[2]
        rend = riff(open("_staging/w47_gated/voice16/" + name, "rb").read())[2]
        d = rend - head
        ms = d / 48.0
        deltas.append(d)
        if abs(ms) >= 1.0:
            over.append((name, ms))
        print("%-24s %9d %9d %+8d %+9.3f" % (name, head, rend, d, ms))

    changed = sum(1 for d in deltas if d)
    print()
    print("files: %d   changed by the render: %d" % (len(deltas), changed))
    print("delta range: %+d .. %+d samples  (%+.3f .. %+.3f ms)"
          % (min(deltas), max(deltas), min(deltas) / 48.0, max(deltas) / 48.0))
    print("at or beyond the test's 1.000 ms bound: %d  %s"
          % (len(over), [n for n, _ in over]))


if __name__ == "__main__":
    main()
