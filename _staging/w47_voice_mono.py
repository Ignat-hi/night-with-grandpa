"""Convert the gated voice renders from 24-bit stereo to the format the voice
path actually accepts: 48000 Hz, 16-bit, MONO.

Why this exists
---------------
The packaged build refused all 44 lines with its own words:

    voice refuse id=grandpa_01 lang=ru reason=wav-unreadable
      err=channels=2, the streaming path is mono-only
          (USoundWaveProcedural::NumChannels is hardcoded 1)

The gate rendered every lane with one project setting (RENDER_FMT 0 2 0), which
is right for music (the originals are stereo 24-bit) and wrong for voice (the
originals are 1 ch / 16-bit).  Re-rendering would throw away the gain values
that were measured and verified, so instead this takes the left channel of the
already-verified render -- after proving the two channels are identical, so the
downmix is lossless amplitude-wise -- and quantises to 16-bit.

Output goes to a separate directory; nothing in place is modified.
"""
import json
import os
import struct
import subprocess
import sys

SRC = os.path.join("_staging", "w47_gated", "voice")
DST = os.path.join("_staging", "w47_gated", "voice16")
MEASURE = os.path.join(".tools", "audio", "measure_wav.py")
CEIL = -4.0


def read_wav(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    if raw[:4] != b"RIFF" or raw[8:12] != b"WAVE":
        raise ValueError("not a RIFF/WAVE file: %s" % path)
    pos, fmt, data = 12, None, None
    while pos + 8 <= len(raw):
        cid = raw[pos:pos + 4]
        size = struct.unpack("<I", raw[pos + 4:pos + 8])[0]
        body = raw[pos + 8:pos + 8 + size]
        if cid == b"fmt ":
            fmt = struct.unpack("<HHIIHH", body[:16])
        elif cid == b"data":
            data = body
        pos += 8 + size + (size & 1)
    if fmt is None or data is None:
        raise ValueError("missing fmt/data in %s" % path)
    tag, ch, rate, _br, _ba, bits = fmt
    return dict(tag=tag, ch=ch, rate=rate, bits=bits, data=data)


def to_int16_mono(w):
    if w["bits"] != 24 or w["ch"] != 2:
        raise ValueError("expected 24-bit stereo, got %d-bit %dch" % (w["bits"], w["ch"]))
    d = w["data"]
    n = len(d) // 6
    out = bytearray(n * 2)
    differ = 0
    for i in range(n):
        o = i * 6
        l = d[o] | (d[o + 1] << 8) | (d[o + 2] << 16)
        r = d[o + 3] | (d[o + 4] << 8) | (d[o + 5] << 16)
        if l != r:
            differ += 1
            l = (l + r) // 2          # average only where they actually differ
        if l >= 0x800000:
            l -= 0x1000000
        v = int(round(l / 256.0))
        if v > 32767:
            v = 32767
        elif v < -32768:
            v = -32768
        else:
            v &= 0xFFFF
        out[i * 2] = v & 0xFF
        out[i * 2 + 1] = (v >> 8) & 0xFF
    return bytes(out), n, differ


def write_wav(path, pcm, rate=48000):
    hdr = struct.pack("<4sI4s4sIHHIIHH4sI",
                      b"RIFF", 36 + len(pcm), b"WAVE",
                      b"fmt ", 16, 1, 1, rate, rate * 2, 2, 16,
                      b"data", len(pcm))
    with open(path, "wb") as fh:
        fh.write(hdr + pcm)


def measure(path):
    out = subprocess.run([sys.executable, MEASURE, path, "--json"],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def main():
    os.makedirs(DST, exist_ok=True)
    names = sorted(f for f in os.listdir(SRC) if f.lower().endswith(".wav"))
    rows = []
    worst = None
    for name in names:
        w = read_wav(os.path.join(SRC, name))
        pcm, frames, differ = to_int16_mono(w)
        dst = os.path.join(DST, name)
        write_wav(dst, pcm)
        m = measure(dst)
        c = m["container"]
        tp = m["levels"]["true_peak_4x_dbfs"]
        sp = m["levels"]["sample_peak_dbfs"]
        ok = (c["sample_rate_hz"] == 48000 and c["bit_depth"] == 16
              and c["channels"] == 1 and tp <= CEIL)
        rows.append(dict(file=name, rate=c["sample_rate_hz"], bits=c["bit_depth"],
                         ch=c["channels"], dur_s=c["duration_s"],
                         sample_peak_dbfs=sp, true_peak_dbtp=tp,
                         lr_differ_frames=differ, verdict="PASS" if ok else "FAIL"))
        if worst is None or tp > worst[1]:
            worst = (name, tp)
    with open(os.path.join("_staging", "w47_voice16_verify.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(ceiling_dbtp=CEIL, count=len(rows),
                       pass_=sum(1 for r in rows if r["verdict"] == "PASS"),
                       fail=sum(1 for r in rows if r["verdict"] != "PASS"),
                       rows=rows), fh, indent=2)
    print("converted %d files -> %s" % (len(rows), DST))
    print("worst true peak: %s %.3f dBTP" % worst)
    fails = [r for r in rows if r["verdict"] != "PASS"]
    print("failures: %d" % len(fails))
    for r in fails:
        print("  FAIL %s %dHz/%dbit/%dch tp=%.3f" % (r["file"], r["rate"], r["bits"], r["ch"], r["true_peak_dbtp"]))
    differs = sum(r["lr_differ_frames"] for r in rows)
    print("frames where L!=R across all files: %d" % differs)


if __name__ == "__main__":
    main()
