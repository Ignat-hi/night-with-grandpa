"""Header parse + REAL level analysis for the A8 outputs.

A file that is the right size but silent is a failure, not a success, so every
row is measured from sample data rather than from metadata.
"""
import struct, os, json, sys
import numpy as np

ROOTS = [r"E:\GNight\Audio\Rendered\A8_resplit\A8_24bit",
         r"E:\GNight\Audio\Rendered\A8_resplit\A8_16bit"]


def parse(p):
    d = open(p, "rb").read()
    riff_ok = (d[0:4] == b"RIFF" and d[8:12] == b"WAVE")
    riff_sz = struct.unpack("<I", d[4:8])[0] if len(d) >= 8 else 0
    i, off, sz, ba, bits, ch, sr, tag = 12, None, None, 1, 0, 0, 0, 0
    chunks = []
    while i < len(d) - 8:
        cid = d[i:i + 4]
        csz = struct.unpack("<I", d[i + 4:i + 8])[0]
        chunks.append(cid.decode("latin1", "replace"))
        if cid == b"fmt ":
            tag, c, s, br, bla, bp = struct.unpack("<HHIIHH", d[i + 8:i + 24])
            ch, sr, ba, bits = c, s, bla, bp
            if bp == 0:
                bits = struct.unpack("<H", d[i + 8 + 26:i + 8 + 28])[0]
        if cid == b"data":
            off, sz = i + 8, csz
        i += 8 + csz + (csz & 1)
    frames = (sz // ba) if sz is not None else 0
    return dict(riff_ok=riff_ok, riff_consistent=(riff_sz + 8 == len(d)),
                bits=bits, ch=ch, sr=sr, frames=frames, bytes=len(d),
                data_off=off, chunks=chunks, data=d[off:off + sz] if off else b"")


def to_float(raw, bits, ch):
    if bits == 16:
        return np.frombuffer(raw, "<i2").reshape(-1, ch).astype(np.float64) / 32768.0
    if bits == 24:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3 * ch).astype(np.int32)
        v = b[:, 0::3] | (b[:, 1::3] << 8) | (b[:, 2::3] << 16)
        v = np.where(v & 0x800000, v - 0x1000000, v)
        return v.reshape(-1, ch).astype(np.float64) / 8388608.0
    raise ValueError(bits)


def db(x):
    return round(float(20 * np.log10(max(x, 1e-12))), 2)


rows = []
for root in ROOTS:
    for name in sorted(os.listdir(root)):
        if not name.lower().endswith(".wav"):
            continue
        p = os.path.join(root, name)
        h = parse(p)
        # A render still in flight has a data chunk whose size is not yet a
        # whole number of frames, and a RIFF size that does not match. Those
        # are reported as IN-PROGRESS, never as a pass.
        if h["data_off"] is None or (h["bytes"] - h["data_off"]) % h["ch"] * (h["bits"] // 8) != 0 \
                or not h["riff_consistent"]:
            print("%-46s IN-PROGRESS or malformed (bytes=%d riff_consistent=%s)"
                  % (name[:46], h["bytes"], h["riff_consistent"]))
            continue
        a = to_float(h["data"], h["bits"], h["ch"])
        sp = float(np.abs(a).max())
        rms = float(np.sqrt((a.astype(np.float64) ** 2).mean()))
        # per-channel identity check (the mono-duplication signature)
        ident = None
        if h["ch"] >= 2:
            pairs = []
            for i in range(0, h["ch"] - 1, 2):
                if i + 1 < h["ch"]:
                    pairs.append(bool(np.array_equal(a[:, i], a[:, i + 1])))
            ident = sum(pairs)
            corr_lr = float(np.corrcoef(a[:, 0], a[:, 1])[0, 1]) if a.shape[0] > 1 else float("nan")
        else:
            corr_lr = None
        # distinct legs
        distinct = 0
        seen = []
        for i in range(h["ch"]):
            if not any(np.array_equal(a[:, i], a[:, j]) for j in seen):
                seen.append(i)
                distinct += 1
        pred = h["frames"] * h["ch"] * h["bits"] // 8 + h["data_off"]
        rows.append(dict(
            tier=os.path.basename(root), file=name, bits=h["bits"], ch=h["ch"],
            sr=h["sr"], frames=h["frames"], secs=round(h["frames"] / h["sr"], 4),
            bytes=h["bytes"], data_off=h["data_off"], pred_bytes=pred,
            bytes_exact=(h["bytes"] == pred), riff_ok=h["riff_ok"],
            riff_consistent=h["riff_consistent"], chunks=",".join(h["chunks"]),
            peak_dbfs=db(sp), rms_dbfs=db(rms),             at_full_scale=int(np.count_nonzero(np.abs(a) >= 0.99999)),
            distinct_legs=distinct, identical_pairs=ident, corr_lr=corr_lr,
            silent=(sp < 1e-6),
        ))
        print("%-46s %2db %2dch %9.4fs peak=%7.2f rms=%7.2f legs=%2d ident=%s %s"
              % (name[:46], h["bits"], h["ch"], rows[-1]["secs"], rows[-1]["peak_dbfs"],
                 rows[-1]["rms_dbfs"], distinct, ident,
                 "SILENT!!" if rows[-1]["silent"] else ""))

json.dump(rows, open(r"E:\GNight\Audio\REAPER\_a8\_a8_output_analysis.json", "w"), indent=1)
print("\n%d files analysed; %d silent; %d byte-exact; %d riff-consistent"
      % (len(rows), sum(r["silent"] for r in rows),
         sum(r["bytes_exact"] for r in rows), sum(r["riff_consistent"] for r in rows)))
