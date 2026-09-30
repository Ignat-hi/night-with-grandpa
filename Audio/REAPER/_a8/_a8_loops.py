"""Loop seam test on the 4 known loop assets.

Seam test = last frame vs first frame as exact integers, per channel.
Unchanged from the A6 procedure so the results are comparable.
"""
import struct, os, json, numpy as np

LOOPS = [
    r"E:\GNight\Audio\Music\PCM16\MUS_Menu_Title.wav",
    r"E:\GNight\Audio\Music\PCM16\MUS_Ambient_Park.wav",
    r"E:\GNight\Audio\Music\PCM16\MUS_Ambient_Factory.wav",
    r"E:\GNight\Audio\Music\PCM16\CS_FINALE_Escape_Dawn.wav",
]

out = []
for p in LOOPS:
    with open(p, "rb") as f:
        d = f.read()
    # locate fmt + data
    i, ch, bits, sr, off, sz, ba = 12, 0, 0, 0, None, None, 1
    while i < len(d) - 8:
        cid = d[i:i + 4]
        csz = struct.unpack("<I", d[i + 4:i + 8])[0]
        if cid == b"fmt ":
            tag, c, s, br, bla, bp = struct.unpack("<HHIIHH", d[i + 8:i + 24])
            ch, sr, ba, bits = c, s, bla, bp
            if bp == 0:
                bits = struct.unpack("<H", d[i + 8 + 26:i + 8 + 28])[0]
        if cid == b"data":
            off, sz = i + 8, csz
        i += 8 + csz + (csz & 1)
    bps = bits // 8
    raw = d[off:off + sz]
    a = np.frombuffer(raw, dtype="<i2").reshape(-1, ch) if bps == 2 else None
    first = a[0].tolist()
    last = a[-1].tolist()
    diff = int(np.abs(a[0].astype(np.int64) - a[-1].astype(np.int64)).max())
    out.append(dict(file=os.path.basename(p), secs=round(a.shape[0] / sr, 4),
                    ch=ch, bits=bits, sr=sr, first=first, last=last,
                    max_abs_diff=diff, seamless=(diff == 0)))

print("%-30s %-9s %-8s %-14s %-14s %-6s %s" % ("LOOP", "LEN(s)", "CH", "FIRST(int)", "LAST(int)", "DIFF", "VERDICT"))
for r in out:
    print("%-30s %-9.3f %-8d %-14s %-14s %-6d %s" % (
        r["file"], r["secs"], r["ch"], r["first"], r["last"], r["max_abs_diff"],
        "SEAMLESS" if r["seamless"] else "NOT SEAMLESS"))
json.dump(out, open(r"E:\GNight\Audio\REAPER\_a8\_a8_loop_seams.json", "w"), indent=1)
