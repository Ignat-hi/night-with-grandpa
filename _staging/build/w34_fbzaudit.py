import io, re, struct, sys, zlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
p = (sys.argv[1] if len(sys.argv) > 1
     else r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm28.fbx")
d = open(p, "rb").read()
print("file:", p.split("\\")[-1], len(d), flush=True)

# mesh vertex extents (all Vertices float64 blocks)
i = vtot = 0
vmax = 0.0
while True:
    k = d.find(b"Vertices", i)
    if k < 0:
        break
    for off in range(k, min(k + 64, len(d) - 12)):
        try:
            count, enc, blen = struct.unpack("<III", d[off:off + 12])
        except Exception:
            continue
        if enc in (0, 1) and 0 < count < 5000000 and 0 < blen < 60000000:
            raw = None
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
            vmax = max(vmax, max(abs(v) for v in vals))
            vtot += m // 3
            break
    i = k + 1
print("mesh verts:", vtot, "max|coord|:", round(vmax, 3), flush=True)

# Lcl Translation triples: min/max per component + count over 1000
i = n = 0
big = 0
tmin = [1e18] * 3
tmax = [-1e18] * 3
while True:
    k = d.find(b"Lcl Translation", i)
    if k < 0:
        break
    tail = d[k + 15:k + 15 + 80]
    vals = []
    j = 0
    while len(vals) < 3 and j < len(tail) - 9:
        if tail[j:j + 1] == b"D":
            try:
                vals.append(struct.unpack("<d", tail[j + 1:j + 9])[0])
                j += 9
                continue
            except Exception:
                pass
        j += 1
    if len(vals) == 3:
        n += 1
        if max(abs(v) for v in vals) > 1000.0:
            big += 1
        for c in range(3):
            tmin[c] = min(tmin[c], vals[c])
            tmax[c] = max(tmax[c], vals[c])
    i = k + 1
print("transl triples:", n, "with max|v|>1000:", big, flush=True)
print("transl min:", tuple(round(v, 3) for v in tmin), flush=True)
print("transl max:", tuple(round(v, 3) for v in tmax), flush=True)

# Lcl Scaling triples equal to 100
i = n100 = 0
while True:
    k = d.find(b"Lcl Scaling", i)
    if k < 0:
        break
    tail = d[k + 11:k + 11 + 80]
    vals = []
    j = 0
    while len(vals) < 3 and j < len(tail) - 9:
        if tail[j:j + 1] == b"D":
            try:
                vals.append(struct.unpack("<d", tail[j + 1:j + 9])[0])
                j += 9
                continue
            except Exception:
                pass
        j += 1
    if len(vals) == 3 and all(abs(v - 100.0) < 1e-9 for v in vals):
        n100 += 1
    i = k + 1
print("scaling triples ==100:", n100, flush=True)

# unit declarations
for name in (b"UnitScaleFactor", b"OriginalUnitScaleFactor"):
    k = d.find(name)
    seg = d[k:k + 80]
    m = re.search(rb"D(.{8})", seg)
    print(name.decode(), "=", struct.unpack("<d", m.group(1))[0] if m else "?",
          flush=True)
