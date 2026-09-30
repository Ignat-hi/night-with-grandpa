import json, os, struct, wave
import numpy as np

GROUPS = json.load(open(r"E:\GNight\Audio\REAPER\_a8\_a8_source_items.json"))


def read_wav(path):
    """Return (frames, ch, bits, srate, data) with data float64 shaped (frames, ch)."""
    with wave.open(path, "rb") as w:
        ch = w.getnchannels()
        sw = w.getsampwidth()
        sr = w.getframerate()
        n = w.getnframes()
        raw = w.readframes(n)
    if sw == 2:
        a = np.frombuffer(raw, dtype="<i2").reshape(-1, ch).astype(np.float64) / 32768.0
        bits = 16
    elif sw == 3:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3 * ch).astype(np.int32)
        v = (b[:, 0::3] | (b[:, 1::3] << 8) | (b[:, 2::3] << 16))
        v = np.where(v & 0x800000, v - 0x1000000, v)
        a = v.reshape(-1, ch).astype(np.float64) / 8388608.0
        bits = 24
    elif sw == 4:
        a = np.frombuffer(raw, dtype="<i4").reshape(-1, ch).astype(np.float64) / 2147483648.0
        bits = 32
    elif sw == 1:
        a = (np.frombuffer(raw, dtype=np.uint8).reshape(-1, ch).astype(np.float64) - 128) / 128.0
        bits = 8
    else:
        raise ValueError("swidth %d" % sw)
    return a, ch, bits, sr


def corr(x, y):
    x = x - x.mean()
    y = y - y.mean()
    d = np.sqrt((x * x).sum() * (y * y).sum())
    if d == 0:
        return float("nan")
    return float((x * y).sum() / d)


rows = []
for g, srcs in GROUPS.items():
    for s in srcs:
        p = s.replace("\\\\", "\\")
        if not os.path.exists(p):
            rows.append(dict(group=g, file=os.path.basename(p), MISSING=True))
            continue
        a, ch, bits, sr = read_wav(p)
        row = dict(group=g, file=os.path.basename(p), ch=ch, bits=bits, sr=sr,
                   frames=int(a.shape[0]), secs=round(a.shape[0] / sr, 3))
        if ch >= 2:
            cs = [round(corr(a[:, i], a[:, i + 1]), 8) for i in range(ch - 1)]
            row["pair_corr"] = cs
            row["min_corr"] = min(cs)
            row["identical"] = bool(all(
                np.array_equal(a[:, i], a[:, i + 1]) for i in range(ch - 1)))
            row["peak_dbfs"] = round(float(20 * np.log10(max(np.abs(a).max(), 1e-12))), 2)
        else:
            row["pair_corr"] = None
            row["min_corr"] = None
            row["identical"] = None
            row["peak_dbfs"] = round(float(20 * np.log10(max(np.abs(a).max(), 1e-12))), 2)
        rows.append(row)

json.dump(rows, open(r"E:\GNight\Audio\REAPER\_a8\_a8_source_measure.json", "w"), indent=1)

for g in GROUPS:
    rs = [r for r in rows if r["group"] == g and not r.get("MISSING")]
    chset = {}
    for r in rs:
        chset.setdefault(r["ch"], []).append(r["file"])
    print(f"\n########## {g}  ({len(rs)} files) ##########")
    for ch in sorted(chset):
        print(f"  ch={ch}: {len(chset[ch])} files")
    # correlation verdict
    idn = [r["file"] for r in rs if r["ch"] >= 2 and r["identical"]]
    spat = [r["file"] for r in rs if r["ch"] >= 2 and not r["identical"]]
    mono = [r["file"] for r in rs if r["ch"] == 1]
    print(f"  MONO sources            : {len(mono)}")
    print(f"  MULTI byte-identical    : {len(idn)}")
    print(f"  MULTI spatially distinct: {len(spat)}")
    for r in rs:
        if r["ch"] >= 2:
            print(f"    {r['file']:<42} ch={r['ch']} {r['bits']}b {r['sr']}Hz "
                  f"paircorr={r['pair_corr']} ident={r['identical']} pk={r['peak_dbfs']}")
    miss = [r["file"] for r in rows if r["group"] == g and r.get("MISSING")]
    if miss:
        print("  MISSING:", miss)
