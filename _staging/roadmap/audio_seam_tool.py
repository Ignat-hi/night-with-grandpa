"""Measure and repair the loop seam of the top-level 24-bit music masters.

Metric, exactly the one used by the v_todos report and by
Audio/Music/_build/deliver_engine.py:seam_metrics():
    for each channel c:  d[c] = | sample(first_frame, c) - sample(last_frame, c) |
    seam = max over channels, expressed in 24-bit LSBs.

Repair mirrors the project's own PCM16 construction (deliver_engine.py:378):
    last_frame := first_frame          # yq[-1, :] = yq[0, :]
i.e. one frame (2 samples) per file is written; every other byte is untouched.

Stdlib only. Run as:
    python -I -X utf8 audio_seam_tool.py measure <dir> <out.json>
    python -I -X utf8 audio_seam_tool.py snap <file> [--apply] <out.json>
"""
import hashlib
import json
import math
import os
import struct
import sys

FULL = 8388608.0  # 2**23


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def parse(path):
    with open(path, "rb") as fh:
        buf = bytearray(fh.read())
    if buf[:4] != b"RIFF" or buf[8:12] != b"WAVE":
        raise ValueError("not RIFF/WAVE: " + path)
    pos, fmt, data_at, data_len = 12, None, None, None
    chunks = []
    while pos + 8 <= len(buf):
        cid = bytes(buf[pos:pos + 4])
        csz = struct.unpack("<I", bytes(buf[pos + 4:pos + 8]))[0]
        chunks.append((cid.decode("latin-1"), pos, csz))
        if cid == b"fmt ":
            fmt = struct.unpack("<HHIIHH", bytes(buf[pos + 8:pos + 24]))
        elif cid == b"data":
            data_at, data_len = pos + 8, csz
            # keep walking: report any chunks after data too
        pos += 8 + csz + (csz & 1)
    if fmt is None or data_at is None:
        raise ValueError("missing fmt/data chunk: " + path)
    tag, nch, rate, byterate, align, bits = fmt
    if bits != 24:
        raise ValueError("%s is %d-bit, expected a 24-bit master" % (path, bits))
    if align != nch * 3:
        raise ValueError("%s block_align %d != %d*3" % (path, align, nch))
    frames = data_len // align
    return dict(buf=buf, tag=tag, ch=nch, rate=rate, bits=bits, align=align,
                data_at=data_at, data_len=data_len, frames=frames, chunks=chunks)


def frame(buf, data_at, align, idx):
    off = data_at + idx * align
    out = []
    for c in range(align // 3):
        p = off + c * 3
        v = buf[p] | (buf[p + 1] << 8) | (buf[p + 2] << 16)
        if v & 0x800000:
            v -= 0x1000000
        out.append(v)
    return out


def put_frame(buf, data_at, align, idx, vals):
    off = data_at + idx * align
    for c, v in enumerate(vals):
        if v < -0x800000 or v > 0x7FFFFF:
            raise ValueError("sample out of 24-bit range: %d" % v)
        if v < 0:
            v += 0x1000000
        p = off + c * 3
        buf[p] = v & 0xFF
        buf[p + 1] = (v >> 8) & 0xFF
        buf[p + 2] = (v >> 16) & 0xFF


def db(x):
    return round(20.0 * math.log10(x / FULL), 3) if x > 0 else None


def measure(path, want_chunks=False):
    w = parse(path)
    buf, at, al, n = w["buf"], w["data_at"], w["align"], w["frames"]
    first = frame(buf, at, al, 0)
    last = frame(buf, at, al, n - 1)
    diffs = [abs(a - b) for a, b in zip(first, last)]
    seam = max(diffs)
    rec = dict(
        file=os.path.basename(path),
        bytes=os.path.getsize(path),
        sha256=sha256(path),
        format="%d Hz / %d-bit / %dch" % (w["rate"], w["bits"], w["ch"]),
        frames=n,
        duration_s=round(n / float(w["rate"]), 6),
        first_frame=first,
        last_frame=last,
        seam_lsb24=seam,
        seam_dbfs=db(seam),
    )
    if want_chunks:
        rec["chunks"] = [(c[0], c[2]) for c in w["chunks"]]
        rec["data_at"] = at
        rec["data_len"] = w["data_len"]
    return rec


def snap(path, apply_):
    w = parse(path)
    buf, at, al, n = w["buf"], w["data_at"], w["align"], w["frames"]
    first = frame(buf, at, al, 0)
    last = frame(buf, at, al, n - 1)
    delta = [a - b for a, b in zip(first, last)]
    rec = dict(file=os.path.basename(path), frames=n, apply=apply_,
               first_frame=first, last_frame_before=last,
               delta_per_channel=delta, seam_before=max(abs(d) for d in delta),
               bytes_changed=0, byte_offsets=[])
    if not apply_:
        rec["seam_after"] = rec["seam_before"]
        return rec
    before_bytes = bytes(buf)
    off = at + (n - 1) * al
    rec["byte_offsets"] = list(range(off, off + al))
    put_frame(buf, at, al, n - 1, first)
    changed = [i for i in range(len(buf)) if buf[i] != before_bytes[i]]
    rec["bytes_changed"] = len(changed)
    rec["changed_offsets"] = changed
    with open(path, "wb") as fh:
        fh.write(bytes(buf))
    after = frame(buf, at, al, n - 1)
    rec["last_frame_after"] = after
    rec["seam_after"] = max(abs(a - b) for a, b in zip(first, after))
    rec["sha256_after"] = sha256(path)
    return rec


def main():
    cmd = sys.argv[1]
    if cmd == "measure":
        root, out = sys.argv[2], sys.argv[3]
        rows = [measure(os.path.join(root, f), want_chunks=True)
                for f in sorted(os.listdir(root))
                if f.lower().endswith(".wav")]
        payload = dict(root=os.path.abspath(root), count=len(rows),
                       seam_metric="max over channels |first_frame - last_frame| LSB24",
                       rows=rows)
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2)
        for r in rows:
            print("%-28s frames=%8d first=%s last=%s seam=%6d LSB24 (%s dBFS)"
                  % (r["file"], r["frames"], r["first_frame"], r["last_frame"],
                     r["seam_lsb24"], r["seam_dbfs"]))
        print("wrote", out)
    elif cmd == "snap":
        path = sys.argv[2]
        apply_ = "--apply" in sys.argv
        out = sys.argv[sys.argv.index("--apply") + 1] if apply_ else sys.argv[3]
        rec = snap(path, apply_)
        print(json.dumps(rec, indent=2))
        if apply_:
            with open(out, "w", encoding="utf-8") as fh:
                json.dump(rec, fh, indent=2)
    else:
        raise SystemExit("unknown command " + cmd)


if __name__ == "__main__":
    main()
