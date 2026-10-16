import io, struct, sys, zlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
d = open(r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm28.fbx", "rb").read()
print("size:", len(d))
# first Vertices float64 array: plausible (count, enc, bytelen) triple
best = None
i = 0
n = 0
while True:
    k = d.find(b"Vertices", i)
    if k < 0 or n > 3:
        break
    for off in range(k, min(k + 64, len(d) - 12)):
        try:
            count, enc, blen = struct.unpack("<III", d[off:off + 12])
        except Exception:
            continue
        if enc in (0, 1) and 0 < count < 5000000 and 0 < blen < 60000000:
            if enc == 0 and blen == count * 8:
                raw = d[off + 12:off + 12 + blen]
            elif enc == 1:
                try:
                    raw = zlib.decompress(d[off + 12:off + 12 + blen])
                except Exception:
                    continue
                if len(raw) != count * 8:
                    continue
            else:
                continue
            m = len(raw) // 8
            if m == 0:
                continue
            vals = struct.unpack("<%dd" % m, raw[:m * 8])
            mx = max(abs(v) for v in vals)
            print("  verts=%d max|coord|=%.4f" % (count // 3, mx))
            n += 1
            break
    i = k + 1
